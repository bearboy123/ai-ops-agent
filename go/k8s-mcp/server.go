package main

import (
	"context"

	"github.com/bearboy123/ai-ops-agent/go/k8s-mcp/k8s"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// ListPodsInput defines the input schema for list_pods.
type ListPodsInput struct {
	Namespace string `json:"namespace" jsonschema:"Kubernetes namespace to inspect"`
}

// ListPodsOutput wraps the list of pod summaries as an object for MCP structured output.
type ListPodsOutput struct {
	Pods []k8s.PodSummary `json:"pods" jsonschema:"pods in the requested namespace"`
}

// PodEventsInput defines the input schema for pod_events.
type PodEventsInput struct {
	Namespace string `json:"namespace" jsonschema:"Kubernetes namespace containing the pod"`
	Pod       string `json:"pod" jsonschema:"pod name"`
	Limit     int    `json:"limit,omitempty" jsonschema:"maximum number of events (capped at 20)"`
}

// PodEventsOutput wraps the list of pod events as an object for MCP structured output.
type PodEventsOutput struct {
	Events []k8s.PodEvent `json:"events" jsonschema:"recent events for the requested pod"`
}

// RolloutStatusInput defines the input schema for rollout_status.
type RolloutStatusInput struct {
	Namespace  string `json:"namespace" jsonschema:"Kubernetes namespace containing the deployment"`
	Deployment string `json:"deployment" jsonschema:"deployment name"`
}

// BuildServer creates an MCP server exposing strictly read-only Kubernetes tools.
func BuildServer(reader *k8s.Reader) *mcp.Server {
	server := mcp.NewServer(&mcp.Implementation{
		Name:    "k8s-mcp",
		Version: "0.1.0",
	}, nil)

	mcp.AddTool(server, &mcp.Tool{
		Name:        "list_pods",
		Description: "List pods in a namespace with phase and total container restarts (read-only).",
	}, func(ctx context.Context, _ *mcp.CallToolRequest, in ListPodsInput) (*mcp.CallToolResult, ListPodsOutput, error) {
		pods, err := reader.ListPods(ctx, in.Namespace)
		if err != nil {
			return nil, ListPodsOutput{}, err
		}
		return nil, ListPodsOutput{Pods: pods}, nil
	})

	mcp.AddTool(server, &mcp.Tool{
		Name:        "pod_events",
		Description: "List recent Kubernetes Events for a pod, capped at 20 (read-only).",
	}, func(ctx context.Context, _ *mcp.CallToolRequest, in PodEventsInput) (*mcp.CallToolResult, PodEventsOutput, error) {
		events, err := reader.PodEvents(ctx, in.Namespace, in.Pod, in.Limit)
		if err != nil {
			return nil, PodEventsOutput{}, err
		}
		return nil, PodEventsOutput{Events: events}, nil
	})

	mcp.AddTool(server, &mcp.Tool{
		Name:        "rollout_status",
		Description: "Inspect rollout replica counts and completion status for a Deployment (read-only).",
	}, func(ctx context.Context, _ *mcp.CallToolRequest, in RolloutStatusInput) (*mcp.CallToolResult, k8s.RolloutSummary, error) {
		status, err := reader.RolloutStatus(ctx, in.Namespace, in.Deployment)
		if err != nil {
			return nil, k8s.RolloutSummary{}, err
		}
		return nil, status, nil
	})

	return server
}
