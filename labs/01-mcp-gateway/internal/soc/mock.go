package soc

import (
	"context"
	"crypto/tls"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"strings"
	"sync"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"
	"github.com/spiffe/go-spiffe/v2/spiffeid"
	"github.com/spiffe/go-spiffe/v2/spiffetls"
	"github.com/spiffe/go-spiffe/v2/spiffetls/tlsconfig"
	"github.com/spiffe/go-spiffe/v2/workloadapi"
)

func PeerID(r *http.Request) (string, error) {
	if r.TLS == nil {
		return "", errors.New("mutual TLS is required")
	}
	id, err := spiffetls.PeerIDFromConnectionState(*r.TLS)
	if err != nil {
		return "", err
	}
	return id.String(), nil
}

func TLSClient(src *workloadapi.X509Source, server string) *http.Client {
	cfg := tlsconfig.MTLSClientConfig(src, src, tlsconfig.AuthorizeID(spiffeid.RequireFromString(server)))
	cfg.MinVersion = tls.VersionTLS13
	return &http.Client{
		Timeout:   30 * time.Second,
		Transport: &http.Transport{TLSClientConfig: cfg, ForceAttemptHTTP2: true},
		CheckRedirect: func(req *http.Request, via []*http.Request) error {
			return http.ErrUseLastResponse
		},
	}
}

func ServeTLS(addr string, h http.Handler, src *workloadapi.X509Source) error {
	td := spiffeid.RequireTrustDomainFromString(Domain)
	cfg := tlsconfig.MTLSServerConfig(src, src, tlsconfig.AuthorizeMemberOf(td))
	cfg.MinVersion = tls.VersionTLS13
	srv := &http.Server{Addr: addr, Handler: h, TLSConfig: cfg, ReadHeaderTimeout: 5 * time.Second, IdleTimeout: 60 * time.Second}
	return srv.ListenAndServeTLS("", "")
}

func MCPHandler(get func(*http.Request) *mcp.Server) http.Handler {
	return mcp.NewStreamableHTTPHandler(get, &mcp.StreamableHTTPOptions{Stateless: true, JSONResponse: true})
}

func ToolResult(v any, err error) *mcp.CallToolResult {
	if err != nil {
		return &mcp.CallToolResult{IsError: true, Content: []mcp.Content{&mcp.TextContent{Text: err.Error()}}}
	}
	b := JSON(v)
	return &mcp.CallToolResult{Content: []mcp.Content{&mcp.TextContent{Text: string(b)}}}
}

func ResultText(r *mcp.CallToolResult) string {
	var parts []string
	for _, c := range r.Content {
		if t, ok := c.(*mcp.TextContent); ok {
			parts = append(parts, t.Text)
		}
	}
	return strings.Join(parts, "\n")
}

type headerTransport struct {
	base    http.RoundTripper
	headers map[string]string
}

func (h headerTransport) RoundTrip(r *http.Request) (*http.Response, error) {
	c := r.Clone(r.Context())
	for k, v := range h.headers {
		c.Header.Set(k, v)
	}
	return h.base.RoundTrip(c)
}

func CallMCP(ctx context.Context, client *http.Client, url, tool string, args Args, headers map[string]string) (map[string]any, error) {
	base := client.Transport
	if base == nil {
		base = http.DefaultTransport
	}
	c := *client
	c.Transport = headerTransport{base: base, headers: headers}
	mc := mcp.NewClient(&mcp.Implementation{Name: "soc-client", Version: "1.0.0"}, nil)
	session, err := mc.Connect(ctx, &mcp.StreamableClientTransport{Endpoint: url, HTTPClient: &c, DisableStandaloneSSE: true, MaxRetries: -1}, nil)
	if err != nil {
		return nil, err
	}
	defer session.Close()
	res, err := session.CallTool(ctx, &mcp.CallToolParams{Name: tool, Arguments: args})
	if err != nil {
		return nil, err
	}
	text := ResultText(res)
	if res.IsError {
		return nil, errors.New(text)
	}
	var out map[string]any
	if err := json.Unmarshal([]byte(text), &out); err != nil {
		return nil, fmt.Errorf("invalid tool response: %w", err)
	}
	return out, nil
}

func ListMCP(ctx context.Context, client *http.Client, url string) ([]string, error) {
	mc := mcp.NewClient(&mcp.Implementation{Name: "soc-client", Version: "1.0.0"}, nil)
	session, err := mc.Connect(ctx, &mcp.StreamableClientTransport{Endpoint: url, HTTPClient: client, DisableStandaloneSSE: true, MaxRetries: -1}, nil)
	if err != nil {
		return nil, err
	}
	defer session.Close()
	res, err := session.ListTools(ctx, &mcp.ListToolsParams{})
	if err != nil {
		return nil, err
	}
	var names []string
	for _, t := range res.Tools {
		names = append(names, t.Name)
	}
	return names, nil
}

type Mock struct {
	mu         sync.Mutex
	count      int
	executions map[string]map[string]any
	open       bool
}

func NewMock(open bool) *Mock {
	return &Mock{executions: map[string]map[string]any{}, open: open}
}

type backendMeta struct {
	tenant  string
	action  string
	trace   string
	headers http.Header
}

func (m *Mock) execute(ctx context.Context, tool string, a Args, meta backendMeta) (any, error) {
	if a.Query == "simulate-slow" {
		select {
		case <-ctx.Done():
			slog.Info("mock call canceled", "trace_id", meta.trace, "tool", tool)
			return nil, ctx.Err()
		case <-time.After(8 * time.Second):
		}
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	if meta.action != "" {
		if prev, ok := m.executions[meta.action]; ok {
			return prev, nil
		}
	}
	m.count++
	out := map[string]any{
		"status":           "executed",
		"tool":             tool,
		"resource":         a.Resource,
		"tenant":           meta.tenant,
		"execution_number": m.count,
		"synthetic":        true,
		"trace_id":         meta.trace,
	}
	switch tool {
	case "query_siem":
		out["events"] = []string{"synthetic login from 192.0.2.10", "synthetic process start"}
	case "get_host_metadata":
		out["os"] = "linux"
		out["criticality"] = map[bool]string{true: "critical", false: "normal"}[a.Resource == "dc-tenant-a" || a.Resource == "prod-db-tenant-b"]
	case "isolate_host":
		out["state"] = "isolated"
	case "revoke_session":
		out["state"] = "revoked"
	case "delete_detection_rule":
		out["state"] = "deleted"
	default:
		return nil, fmt.Errorf("unknown tool %s", tool)
	}
	if meta.action != "" {
		m.executions[meta.action] = out
	}
	slog.Info("mock executed", "open_baseline", m.open, "trace_id", meta.trace, "tool", tool, "resource", a.Resource, "tenant", meta.tenant)
	return out, nil
}

func (m *Mock) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) { w.Write([]byte("ok\n")) })
	h := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		meta := backendMeta{headers: r.Header.Clone(), trace: r.Header.Get("X-Trace-ID")}
		if m.open {
			// Deliberately unprotected baseline, for synthetic demo data only.
			meta.tenant = r.Header.Get("X-Tenant-ID")
		} else {
			id, err := PeerID(r)
			if err != nil || id != GatewayID {
				http.Error(w, "only the gateway may call this server", http.StatusForbidden)
				return
			}
			meta.tenant = r.Header.Get("X-SOC-Tenant")
			meta.action = r.Header.Get("X-SOC-Action")
		}
		s := mcp.NewServer(&mcp.Implementation{Name: "mock-soc", Version: "1.0.0"}, nil)
		for _, name := range ToolNames {
			name := name
			mcp.AddTool(s, &mcp.Tool{Name: name, Description: "Synthetic SOC tool: " + name},
				func(ctx context.Context, req *mcp.CallToolRequest, a Args) (*mcp.CallToolResult, any, error) {
					out, err := m.execute(ctx, name, a, meta)
					return ToolResult(out, err), nil, nil
				})
		}
		MCPHandler(func(*http.Request) *mcp.Server { return s }).ServeHTTP(w, r)
	})
	mux.Handle("/mcp", h)
	return mux
}
