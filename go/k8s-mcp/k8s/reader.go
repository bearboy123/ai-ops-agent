// Package k8s provides read-only Kubernetes inspection helpers backed by kubernetes.Interface.
package k8s

import (
	"context"
	"fmt"
	"sort"
	"strings"
	"time"

	appsv1 "k8s.io/api/apps/v1"
	corev1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/fields"
	"k8s.io/client-go/kubernetes"
)

const MaxPodEventsLimit = 20

// PodSummary is a compact read-only snapshot of a pod.
type PodSummary struct {
	Name     string `json:"name" jsonschema:"pod name"`
	Phase    string `json:"phase" jsonschema:"current pod lifecycle phase"`
	Restarts int32  `json:"restarts" jsonschema:"total container restart count"`
}

// PodEvent is a compact read-only Kubernetes Event for a pod.
type PodEvent struct {
	Type      string `json:"type" jsonschema:"event type (Normal or Warning)"`
	Reason    string `json:"reason" jsonschema:"short machine-readable event reason"`
	Message   string `json:"message" jsonschema:"human-readable event message"`
	Count     int32  `json:"count" jsonschema:"number of times the event occurred"`
	Timestamp string `json:"timestamp" jsonschema:"last observed RFC3339 timestamp"`
}

// RolloutSummary is a compact read-only view of a Deployment rollout.
type RolloutSummary struct {
	Name               string `json:"name" jsonschema:"deployment name"`
	Namespace          string `json:"namespace" jsonschema:"deployment namespace"`
	Desired            int32  `json:"desired" jsonschema:"desired replica count"`
	Updated            int32  `json:"updated" jsonschema:"updated replica count"`
	Ready              int32  `json:"ready" jsonschema:"ready replica count"`
	Available          int32  `json:"available" jsonschema:"available replica count"`
	Generation         int64  `json:"generation" jsonschema:"spec generation"`
	ObservedGeneration int64  `json:"observed_generation" jsonschema:"controller observed generation"`
	Complete           bool   `json:"complete" jsonschema:"true when rollout has converged"`
	Message            string `json:"message" jsonschema:"latest progressing condition message"`
}

// Reader executes strictly read-only queries against a Kubernetes API client.
type Reader struct {
	client kubernetes.Interface
}

// NewReader creates a new read-only Reader.
func NewReader(client kubernetes.Interface) *Reader {
	return &Reader{client: client}
}

// ListPods lists pods in namespace with phase and total container restart count.
func (r *Reader) ListPods(ctx context.Context, namespace string) ([]PodSummary, error) {
	ns := strings.TrimSpace(namespace)
	if ns == "" {
		return nil, fmt.Errorf("namespace is required")
	}
	list, err := r.client.CoreV1().Pods(ns).List(ctx, metav1.ListOptions{})
	if err != nil {
		return nil, fmt.Errorf("list pods in %s: %w", ns, err)
	}
	out := make([]PodSummary, 0, len(list.Items))
	for _, pod := range list.Items {
		var restarts int32
		for _, cs := range pod.Status.ContainerStatuses {
			restarts += cs.RestartCount
		}
		for _, cs := range pod.Status.InitContainerStatuses {
			restarts += cs.RestartCount
		}
		out = append(out, PodSummary{
			Name:     pod.Name,
			Phase:    string(pod.Status.Phase),
			Restarts: restarts,
		})
	}
	sort.Slice(out, func(i, j int) bool { return out[i].Name < out[j].Name })
	return out, nil
}

// PodEvents lists up to limit (capped at MaxPodEventsLimit) events for pod in namespace.
func (r *Reader) PodEvents(ctx context.Context, namespace, pod string, limit int) ([]PodEvent, error) {
	ns := strings.TrimSpace(namespace)
	podName := strings.TrimSpace(pod)
	if ns == "" {
		return nil, fmt.Errorf("namespace is required")
	}
	if podName == "" {
		return nil, fmt.Errorf("pod is required")
	}
	if limit <= 0 || limit > MaxPodEventsLimit {
		limit = MaxPodEventsLimit
	}

	selector := fields.AndSelectors(
		fields.OneTermEqualSelector("involvedObject.kind", "Pod"),
		fields.OneTermEqualSelector("involvedObject.name", podName),
	).String()

	list, err := r.client.CoreV1().Events(ns).List(ctx, metav1.ListOptions{
		FieldSelector: selector,
	})
	if err != nil {
		return nil, fmt.Errorf("list events for pod %s/%s: %w", ns, podName, err)
	}

	// Filter in-memory too because client-go's fake clientset ignores FieldSelector.
	matched := make([]corev1.Event, 0, len(list.Items))
	for _, ev := range list.Items {
		if ev.InvolvedObject.Kind != "Pod" || ev.InvolvedObject.Name != podName {
			continue
		}
		matched = append(matched, ev)
	}

	sort.Slice(matched, func(i, j int) bool {
		return eventTime(matched[i]).After(eventTime(matched[j]))
	})
	if len(matched) > limit {
		matched = matched[:limit]
	}

	out := make([]PodEvent, 0, len(matched))
	for _, ev := range matched {
		ts := eventTime(ev)
		formatted := ""
		if !ts.IsZero() {
			formatted = ts.UTC().Format(time.RFC3339)
		}
		out = append(out, PodEvent{
			Type:      ev.Type,
			Reason:    ev.Reason,
			Message:   ev.Message,
			Count:     ev.Count,
			Timestamp: formatted,
		})
	}
	return out, nil
}

// RolloutStatus returns the current rollout summary for a Deployment.
func (r *Reader) RolloutStatus(ctx context.Context, namespace, deployment string) (RolloutSummary, error) {
	ns := strings.TrimSpace(namespace)
	name := strings.TrimSpace(deployment)
	if ns == "" {
		return RolloutSummary{}, fmt.Errorf("namespace is required")
	}
	if name == "" {
		return RolloutSummary{}, fmt.Errorf("deployment is required")
	}

	dep, err := r.client.AppsV1().Deployments(ns).Get(ctx, name, metav1.GetOptions{})
	if err != nil {
		return RolloutSummary{}, fmt.Errorf("get deployment %s/%s: %w", ns, name, err)
	}

	var desired int32 = 1
	if dep.Spec.Replicas != nil {
		desired = *dep.Spec.Replicas
	}

	complete := dep.Status.ObservedGeneration >= dep.Generation &&
		dep.Status.UpdatedReplicas == desired &&
		dep.Status.AvailableReplicas == desired &&
		dep.Status.Replicas == desired

	msg := ""
	for _, cond := range dep.Status.Conditions {
		if cond.Type == appsv1.DeploymentProgressing {
			msg = cond.Message
			break
		}
	}

	return RolloutSummary{
		Name:               dep.Name,
		Namespace:          dep.Namespace,
		Desired:            desired,
		Updated:            dep.Status.UpdatedReplicas,
		Ready:              dep.Status.ReadyReplicas,
		Available:          dep.Status.AvailableReplicas,
		Generation:         dep.Generation,
		ObservedGeneration: dep.Status.ObservedGeneration,
		Complete:           complete,
		Message:            msg,
	}, nil
}

func eventTime(ev corev1.Event) time.Time {
	if !ev.LastTimestamp.IsZero() {
		return ev.LastTimestamp.Time
	}
	if !ev.EventTime.IsZero() {
		return ev.EventTime.Time
	}
	return ev.CreationTimestamp.Time
}
