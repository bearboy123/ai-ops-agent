package main

import (
	"context"
	"strings"
	"testing"

	"github.com/bearboy123/ai-ops-agent/go/k8s-mcp/k8s"
	"github.com/modelcontextprotocol/go-sdk/mcp"
	appsv1 "k8s.io/api/apps/v1"
	corev1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/client-go/kubernetes/fake"
)

func TestBuildServerListsAndCallsReadOnlyTools(t *testing.T) {
	replicas := int32(2)
	client := fake.NewSimpleClientset(
		&corev1.Pod{
			ObjectMeta: metav1.ObjectMeta{Name: "api-0", Namespace: "prod"},
			Status: corev1.PodStatus{
				Phase:             corev1.PodRunning,
				ContainerStatuses: []corev1.ContainerStatus{{Name: "api", RestartCount: 4}},
			},
		},
		&corev1.Event{
			ObjectMeta:     metav1.ObjectMeta{Name: "ev-1", Namespace: "prod"},
			InvolvedObject: corev1.ObjectReference{Kind: "Pod", Name: "api-0"},
			Type:           corev1.EventTypeWarning,
			Reason:         "CrashLoopBackOff",
			Message:        "back-off restarting failed container",
			Count:          3,
		},
		&appsv1.Deployment{
			ObjectMeta: metav1.ObjectMeta{Name: "api", Namespace: "prod", Generation: 2},
			Spec:       appsv1.DeploymentSpec{Replicas: &replicas},
			Status: appsv1.DeploymentStatus{
				ObservedGeneration: 2,
				Replicas:           2,
				UpdatedReplicas:    2,
				ReadyReplicas:      2,
				AvailableReplicas:  2,
			},
		},
	)

	server := BuildServer(k8s.NewReader(client))
	serverTransport, clientTransport := mcp.NewInMemoryTransports()

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	serverSession, err := server.Connect(ctx, serverTransport, nil)
	if err != nil {
		t.Fatalf("server.Connect failed: %v", err)
	}
	defer serverSession.Close()

	mcpClient := mcp.NewClient(&mcp.Implementation{Name: "test-client", Version: "0.0.1"}, nil)
	session, err := mcpClient.Connect(ctx, clientTransport, nil)
	if err != nil {
		t.Fatalf("client.Connect failed: %v", err)
	}
	defer session.Close()

	listed, err := session.ListTools(ctx, nil)
	if err != nil {
		t.Fatalf("ListTools failed: %v", err)
	}

	got := map[string]bool{}
	for _, tool := range listed.Tools {
		got[tool.Name] = true
	}
	for _, want := range []string{"list_pods", "pod_events", "rollout_status"} {
		if !got[want] {
			t.Fatalf("missing expected tool %q in %v", want, got)
		}
	}
	if len(got) != 3 {
		t.Fatalf("expected exactly 3 read-only tools, got %v", got)
	}

	podsRes, err := session.CallTool(ctx, &mcp.CallToolParams{
		Name:      "list_pods",
		Arguments: map[string]any{"namespace": "prod"},
	})
	if err != nil {
		t.Fatalf("CallTool(list_pods) failed: %v", err)
	}
	if podsRes.IsError || len(podsRes.Content) == 0 {
		t.Fatalf("unexpected list_pods result: %+v", podsRes)
	}
	text := podsRes.Content[0].(*mcp.TextContent).Text
	if !strings.Contains(text, "api-0") || !strings.Contains(text, `"restarts":4`) {
		t.Fatalf("unexpected list_pods payload: %s", text)
	}

	eventsRes, err := session.CallTool(ctx, &mcp.CallToolParams{
		Name:      "pod_events",
		Arguments: map[string]any{"namespace": "prod", "pod": "api-0", "limit": 5},
	})
	if err != nil {
		t.Fatalf("CallTool(pod_events) failed: %v", err)
	}
	evText := eventsRes.Content[0].(*mcp.TextContent).Text
	if eventsRes.IsError || !strings.Contains(evText, "CrashLoopBackOff") {
		t.Fatalf("unexpected pod_events payload: %s", evText)
	}

	rolloutRes, err := session.CallTool(ctx, &mcp.CallToolParams{
		Name:      "rollout_status",
		Arguments: map[string]any{"namespace": "prod", "deployment": "api"},
	})
	if err != nil {
		t.Fatalf("CallTool(rollout_status) failed: %v", err)
	}
	rText := rolloutRes.Content[0].(*mcp.TextContent).Text
	if rolloutRes.IsError || !strings.Contains(rText, `"complete":true`) {
		t.Fatalf("unexpected rollout_status payload: %s", rText)
	}
}
