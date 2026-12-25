package k8s

import (
	"context"
	"fmt"
	"testing"
	"time"

	appsv1 "k8s.io/api/apps/v1"
	corev1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/client-go/kubernetes/fake"
)

func int32Ptr(v int32) *int32 { return &v }

func TestListPods(t *testing.T) {
	client := fake.NewSimpleClientset(
		&corev1.Pod{
			ObjectMeta: metav1.ObjectMeta{Name: "api-1", Namespace: "prod"},
			Status: corev1.PodStatus{
				Phase: corev1.PodRunning,
				InitContainerStatuses: []corev1.ContainerStatus{
					{Name: "init", RestartCount: 1},
				},
				ContainerStatuses: []corev1.ContainerStatus{
					{Name: "app", RestartCount: 2},
					{Name: "sidecar", RestartCount: 3},
				},
			},
		},
		&corev1.Pod{
			ObjectMeta: metav1.ObjectMeta{Name: "api-0", Namespace: "prod"},
			Status:     corev1.PodStatus{Phase: corev1.PodPending},
		},
		&corev1.Pod{
			ObjectMeta: metav1.ObjectMeta{Name: "other", Namespace: "staging"},
			Status:     corev1.PodStatus{Phase: corev1.PodRunning},
		},
	)

	reader := NewReader(client)
	pods, err := reader.ListPods(context.Background(), "prod")
	if err != nil {
		t.Fatalf("ListPods returned error: %v", err)
	}
	if len(pods) != 2 {
		t.Fatalf("expected 2 pods, got %d", len(pods))
	}
	if pods[0].Name != "api-0" || pods[0].Phase != "Pending" || pods[0].Restarts != 0 {
		t.Fatalf("unexpected first pod: %+v", pods[0])
	}
	if pods[1].Name != "api-1" || pods[1].Phase != "Running" || pods[1].Restarts != 6 {
		t.Fatalf("unexpected second pod: %+v", pods[1])
	}

	if _, err := reader.ListPods(context.Background(), "   "); err == nil {
		t.Fatal("expected error for empty namespace")
	}
}

func TestPodEventsFiltersAndCapsLimit(t *testing.T) {
	base := time.Date(2026, 12, 25, 12, 0, 0, 0, time.UTC)
	objs := make([]runtime.Object, 0, 26)
	for i := 0; i < 25; i++ {
		objs = append(objs, &corev1.Event{
			ObjectMeta: metav1.ObjectMeta{
				Name:      fmt.Sprintf("ev-%02d", i),
				Namespace: "prod",
			},
			InvolvedObject: corev1.ObjectReference{Kind: "Pod", Name: "api-0"},
			Type:           corev1.EventTypeWarning,
			Reason:         "BackOff",
			Message:        fmt.Sprintf("event %d", i),
			Count:          int32(i + 1),
			LastTimestamp:  metav1.NewTime(base.Add(time.Duration(i) * time.Minute)),
		})
	}
	objs = append(objs, &corev1.Event{
		ObjectMeta:     metav1.ObjectMeta{Name: "other-pod", Namespace: "prod"},
		InvolvedObject: corev1.ObjectReference{Kind: "Pod", Name: "worker-0"},
		Type:           corev1.EventTypeNormal,
		Reason:         "Started",
		Message:        "unrelated",
		LastTimestamp:  metav1.NewTime(base.Add(time.Hour)),
	})

	reader := NewReader(fake.NewSimpleClientset(objs...))
	events, err := reader.PodEvents(context.Background(), "prod", "api-0", 99)
	if err != nil {
		t.Fatalf("PodEvents returned error: %v", err)
	}
	if len(events) != MaxPodEventsLimit {
		t.Fatalf("expected limit cap %d, got %d", MaxPodEventsLimit, len(events))
	}
	if events[0].Message != "event 24" {
		t.Fatalf("expected newest event first, got %q", events[0].Message)
	}

	limited, err := reader.PodEvents(context.Background(), "prod", "api-0", 3)
	if err != nil {
		t.Fatalf("PodEvents(limit=3) returned error: %v", err)
	}
	if len(limited) != 3 {
		t.Fatalf("expected 3 events, got %d", len(limited))
	}
	if _, err := reader.PodEvents(context.Background(), "prod", "", 5); err == nil {
		t.Fatal("expected error for empty pod name")
	}
}

func TestRolloutStatus(t *testing.T) {
	client := fake.NewSimpleClientset(
		&appsv1.Deployment{
			ObjectMeta: metav1.ObjectMeta{
				Name:       "checkout",
				Namespace:  "prod",
				Generation: 5,
			},
			Spec: appsv1.DeploymentSpec{Replicas: int32Ptr(3)},
			Status: appsv1.DeploymentStatus{
				ObservedGeneration: 5,
				Replicas:           3,
				UpdatedReplicas:    3,
				ReadyReplicas:      3,
				AvailableReplicas:  3,
				Conditions: []appsv1.DeploymentCondition{
					{
						Type:    appsv1.DeploymentProgressing,
						Message: `ReplicaSet "checkout-abc" has successfully progressed.`,
					},
				},
			},
		},
		&appsv1.Deployment{
			ObjectMeta: metav1.ObjectMeta{
				Name:       "payments",
				Namespace:  "prod",
				Generation: 4,
			},
			Spec: appsv1.DeploymentSpec{Replicas: int32Ptr(2)},
			Status: appsv1.DeploymentStatus{
				ObservedGeneration: 3,
				Replicas:           3,
				UpdatedReplicas:    1,
				ReadyReplicas:      1,
				AvailableReplicas:  1,
			},
		},
	)

	reader := NewReader(client)
	healthy, err := reader.RolloutStatus(context.Background(), "prod", "checkout")
	if err != nil {
		t.Fatalf("RolloutStatus(checkout) returned error: %v", err)
	}
	if !healthy.Complete || healthy.Desired != 3 || healthy.Available != 3 {
		t.Fatalf("unexpected healthy rollout: %+v", healthy)
	}

	progressing, err := reader.RolloutStatus(context.Background(), "prod", "payments")
	if err != nil {
		t.Fatalf("RolloutStatus(payments) returned error: %v", err)
	}
	if progressing.Complete {
		t.Fatalf("expected progressing rollout to be incomplete: %+v", progressing)
	}

	if _, err := reader.RolloutStatus(context.Background(), "prod", "missing"); err == nil {
		t.Fatal("expected error for missing deployment")
	}
}
