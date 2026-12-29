package soc

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"strings"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"
	"github.com/redis/go-redis/v9"
	"go.temporal.io/sdk/client"
	"go.temporal.io/sdk/temporal"
	"go.temporal.io/sdk/workflow"
)

type Gateway struct {
	replica  string
	redis    *redis.Client
	controls *Controls
	fga      *FGA
	audit    *Audit
	temporal client.Client
	backend  *http.Client
	mockURL  string
	analysts map[string]ed25519.PublicKey
	release  ed25519.PublicKey
}

func StripIdentity(h http.Header) {
	for k := range h {
		l := strings.ToLower(k)
		if strings.HasPrefix(l, "x-tenant") || strings.HasPrefix(l, "x-user") ||
			strings.HasPrefix(l, "x-spiffe") || strings.HasPrefix(l, "x-soc") ||
			strings.HasPrefix(l, "x-forwarded-") || strings.HasPrefix(l, "x-client") ||
			l == "x-identity" || l == "x-role" || l == "x-agent-id" ||
			l == "forwarded" || l == "x-trace-id" || l == "authorization" {
			delete(h, k)
		}
	}
}

func (g *Gateway) record(ctx context.Context, a Action, decision, detail, approver string) error {
	e := AuditEntry{
		TraceID: a.TraceID, SPIFFEID: a.Caller.SPIFFEID, Tenant: a.Caller.Tenant,
		Tool: a.Tool, ArgsHash: Digest(JSON(a.Args)), Decision: decision,
		Detail: detail, Approver: approver,
	}
	if err := g.audit.Add(e); err != nil {
		slog.Error("audit write failed", "trace_id", a.TraceID, "error", err)
		return err
	}
	Metrics.decision(decision)
	slog.Info("gateway decision", "replica", g.replica, "trace_id", a.TraceID, "action_id", a.ID,
		"spiffe_id", a.Caller.SPIFFEID, "tenant", a.Caller.Tenant, "tool", a.Tool,
		"model", a.Model, "decision", decision, "detail", detail)
	return nil
}

func (g *Gateway) deny(ctx context.Context, a Action, err error) (any, error) {
	if e := g.record(ctx, a, "denied", err.Error(), ""); e != nil {
		return nil, e
	}
	return nil, err
}

func (g *Gateway) Invoke(ctx context.Context, who Identity, tool string, args Args, trace string) (any, error) {
	start := time.Now()
	a := Action{ID: RandomID(), TraceID: trace, Caller: who, Tool: tool, Args: args}
	if err := Validate(tool, args); err != nil {
		return g.deny(ctx, a, err)
	}

	tier := "small"
	if Tools[tool].HighRisk {
		tier = "large"
	} else {
		if stored, err := g.redis.Get(ctx, "soc:route:"+who.Tenant+":"+args.CaseID).Result(); err == nil {
			tier = stored
		} else if !errors.Is(err, redis.Nil) {
			return g.deny(ctx, a, fmt.Errorf("routing state unavailable: %w", err))
		}
	}
	a.Model = ModelVersion(tier)

	callCtx, done, err := g.controls.Track(ctx, who.Tenant, tool)
	if err != nil {
		return g.deny(ctx, a, err)
	}
	defer done()

	if err := Authorize(callCtx, g.fga.Check, who, tool, args); err != nil {
		return g.deny(ctx, a, err)
	}
	fingerprint := tool + ":" + Digest(JSON(args))
	if err := Charge(callCtx, g.redis, who.Tenant, args.CaseID, fingerprint, Estimate(tier)); err != nil {
		return g.deny(ctx, a, err)
	}
	if !Tools[tool].HighRisk {
		Metrics.latency(time.Since(start))
		return g.execute(callCtx, a, "")
	}

	grant, err := g.findGrant(callCtx, a)
	if err != nil {
		// A missing or invalid grant means human approval is required.
		slog.Info("autonomy not granted", "trace_id", trace, "reason", err.Error())
	}
	if grant != "" {
		a.Manifest = grant
		Metrics.latency(time.Since(start))
		return g.execute(callCtx, a, "")
	}

	if err := g.redis.Set(ctx, "soc:action:"+a.ID, JSON(a), 24*time.Hour).Err(); err != nil {
		return g.deny(ctx, a, err)
	}
	if err := g.record(ctx, a, "pending", "human approval required", ""); err != nil {
		return nil, err
	}
	_, err = g.temporal.ExecuteWorkflow(ctx, client.StartWorkflowOptions{
		ID: "soc-" + a.ID, TaskQueue: TaskQueue, WorkflowExecutionTimeout: 24 * time.Hour,
	}, ApprovalWorkflow, a)
	if err != nil {
		return g.deny(ctx, a, fmt.Errorf("cannot start approval workflow: %w", err))
	}
	Metrics.latency(time.Since(start))
	return M{"status": "pending_approval", "action_id": a.ID, "workflow_id": "soc-" + a.ID, "trace_id": trace, "tool": tool, "resource": args.Resource}, nil
}

func (g *Gateway) findGrant(ctx context.Context, a Action) (string, error) {
	grants, err := g.redis.HGetAll(ctx, "soc:grants").Result()
	if err != nil {
		return "", err
	}
	key := grantKey(a.Caller.Tenant, a.Model, a.Tool)
	for raw, sig := range grants {
		var m Manifest
		if json.Unmarshal([]byte(raw), &m) != nil || grantKey(m.Tenant, m.ModelVersion, m.Tool) != key {
			continue
		}
		var s Signed
		if err := json.Unmarshal([]byte(sig), &s); err != nil {
			return "", err
		}
		if _, err := EligibleForAutonomy(s, g.release, a.Caller.Tenant, a.Model, a.Tool, time.Now()); err != nil {
			return "", err
		}
		revoked, err := g.redis.SIsMember(ctx, "soc:revoked", m.ID).Result()
		if err != nil {
			return "", err
		}
		if !revoked {
			return m.ID, nil
		}
	}
	return "", nil
}

func grantKey(tenant, model, tool string) string { return tenant + "|" + model + "|" + tool }

func (g *Gateway) execute(ctx context.Context, a Action, approver string) (any, error) {
	ctx, done, err := g.controls.Track(ctx, a.Caller.Tenant, a.Tool)
	if err != nil {
		return g.deny(ctx, a, err)
	}
	defer done()

	// Recheck permissions immediately before executing, including after a long approval wait.
	if err := Authorize(ctx, g.fga.Check, a.Caller, a.Tool, a.Args); err != nil {
		return g.deny(ctx, a, err)
	}
	if a.Manifest != "" {
		grant, err := g.findGrant(ctx, a)
		if err != nil || grant != a.Manifest {
			return g.deny(ctx, a, errors.New("autonomy grant is no longer valid"))
		}
	}
	detail := "action=" + a.ID
	if a.Manifest != "" {
		detail += " manifest=" + a.Manifest
	}
	// Write the intent before the side effect. If this fails, do not execute.
	if err := g.record(ctx, a, "authorized", detail, approver); err != nil {
		return nil, err
	}
	out, err := CallMCP(ctx, g.backend, g.mockURL, a.Tool, a.Args, map[string]string{
		"X-SOC-Tenant": a.Caller.Tenant,
		"X-SOC-Action": a.ID,
		"X-Trace-ID":   a.TraceID,
	})
	if err != nil {
		if e := g.record(ctx, a, "failed", err.Error(), approver); e != nil {
			return nil, e
		}
		if killed := g.controls.Check(context.Background(), a.Caller.Tenant, a.Tool); killed != nil {
			return nil, killed
		}
		return nil, err
	}
	if err := g.record(ctx, a, "executed", detail, approver); err != nil {
		return nil, err
	}
	return out, nil
}

type ApprovalResult struct {
	Status string `json:"status"`
	Detail string `json:"detail,omitempty"`
}

func ApprovalWorkflow(ctx workflow.Context, a Action) (ApprovalResult, error) {
	ch := workflow.GetSignalChannel(ctx, "approval")
	timer := workflow.NewTimer(ctx, approvalWait())
	var signed Signed
	timedOut := false
	workflow.NewSelector(ctx).
		AddReceive(ch, func(c workflow.ReceiveChannel, more bool) { c.Receive(ctx, &signed) }).
		AddFuture(timer, func(workflow.Future) { timedOut = true }).
		Select(ctx)
	actx := workflow.WithActivityOptions(ctx, workflow.ActivityOptions{
		StartToCloseTimeout: time.Minute,
		RetryPolicy:         &temporal.RetryPolicy{MaximumAttempts: 1},
	})
	var res ApprovalResult
	var g *Gateway // Temporal resolves activity methods by name.
	if timedOut {
		err := workflow.ExecuteActivity(actx, g.ExpireActivity, a).Get(ctx, nil)
		return ApprovalResult{Status: "expired", Detail: "no approval received; action not executed"}, err
	}
	err := workflow.ExecuteActivity(actx, g.ApprovedActivity, a, signed).Get(ctx, &res)
	return res, err
}

// The gateway starts workflows with a fixed timeout recorded below.
func approvalWait() time.Duration {
	if v := Env("APPROVAL_TIMEOUT", ""); v != "" {
		if d, err := time.ParseDuration(v); err == nil && d > 0 {
			return d
		}
	}
	return 10 * time.Minute
}

func (g *Gateway) ExpireActivity(ctx context.Context, a Action) error {
	return g.record(ctx, a, "expired", "approval timed out", "")
}

func (g *Gateway) ApprovedActivity(ctx context.Context, a Action, s Signed) (ApprovalResult, error) {
	p, err := VerifyApproval(s, a, g.analysts, time.Now())
	if err != nil {
		_, e := g.deny(ctx, a, err)
		return ApprovalResult{Status: "denied", Detail: e.Error()}, nil
	}
	if !p.Approve {
		err := g.record(ctx, a, "rejected", "analyst rejected the action", p.Analyst)
		return ApprovalResult{Status: "rejected"}, err
	}
	// Consume the approval once.
	ok, err := g.redis.SetNX(ctx, "soc:approval-used:"+a.ID, "1", 48*time.Hour).Result()
	if err != nil {
		return ApprovalResult{}, err
	}
	if !ok {
		return ApprovalResult{Status: "denied", Detail: "approval already used"}, nil
	}
	_, err = g.execute(ctx, a, p.Analyst)
	if err != nil {
		return ApprovalResult{Status: "denied", Detail: err.Error()}, nil
	}
	return ApprovalResult{Status: "executed"}, nil
}

func readJSON(w http.ResponseWriter, r *http.Request, v any) error {
	d := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1<<20))
	d.DisallowUnknownFields()
	if err := d.Decode(v); err != nil {
		return err
	}
	var extra any
	if err := d.Decode(&extra); err != io.EOF {
		return errors.New("expected one JSON value")
	}
	return nil
}

func writeJSON(w http.ResponseWriter, code int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	w.Write(append(JSON(v), '\n'))
}

func respond(w http.ResponseWriter, v any, err error) {
	if err != nil {
		writeJSON(w, http.StatusForbidden, M{"status": "denied", "error": err.Error()})
		return
	}
	writeJSON(w, http.StatusOK, v)
}

var installGrantLua = `
local m = cjson.decode(ARGV[1])
if redis.call("SISMEMBER", "soc:revoked", m.id) == 1 or redis.call("SISMEMBER", "soc:seen-grants", m.id) == 1 then
 return 0
end
redis.call("SADD", "soc:seen-grants", m.id)
local grants = redis.call("HGETALL", "soc:grants")
for i = 1, #grants, 2 do
 local old = cjson.decode(grants[i])
 if old.tenant == m.tenant and old.model_version == m.model_version and old.tool == m.tool then
   redis.call("HDEL", "soc:grants", grants[i])
   redis.call("SADD", "soc:revoked", old.id)
 end
end
redis.call("HSET", "soc:grants", ARGV[1], ARGV[2])
return 1
`

func (g *Gateway) Handler() http.Handler {
	mux := http.NewServeMux()
	type handler func(w http.ResponseWriter, r *http.Request, id, trace string)

	handle := func(path string, fn handler) {
		mux.HandleFunc(path, func(w http.ResponseWriter, r *http.Request) {
			StripIdentity(r.Header)
			id, err := PeerID(r)
			if err != nil {
				http.Error(w, err.Error(), http.StatusUnauthorized)
				return
			}
			trace := RandomID()
			w.Header().Set("X-Trace-ID", trace)
			if r.Method != http.MethodPost {
				http.Error(w, "POST required", http.StatusMethodNotAllowed)
				return
			}
			fn(w, r, id, trace)
		})
	}

	mcpHandler := func(w http.ResponseWriter, r *http.Request, id, trace string) {
		who, err := ParseAgent(id)
		if err != nil {
			_, _ = g.deny(r.Context(), Action{TraceID: trace, Caller: Identity{SPIFFEID: id}}, err)
			respond(w, nil, err)
			return
		}
		s := mcp.NewServer(&mcp.Implementation{Name: "soc-gateway", Version: "1.0.0"}, nil)
		for _, name := range ToolNames {
			name := name
			mcp.AddTool(s, &mcp.Tool{Name: name, Description: "Governed SOC tool: " + name},
				func(ctx context.Context, req *mcp.CallToolRequest, a Args) (*mcp.CallToolResult, any, error) {
					out, err := g.Invoke(r.Context(), who, name, a, trace)
					return ToolResult(out, err), nil, nil
				})
		}
		MCPHandler(func(*http.Request) *mcp.Server { return s }).ServeHTTP(w, r)
	}
	handle("/mcp", mcpHandler)

	handle("/whoami", func(w http.ResponseWriter, r *http.Request, id, trace string) {
		writeJSON(w, 200, M{"verified_spiffe_id": id, "trace_id": trace, "replica": g.replica, "remaining_identity_headers": identityHeaders(r.Header)})
	})

	handle("/admin/kill", func(w http.ResponseWriter, r *http.Request, id, trace string) {
		if id != OperatorID {
			_, err := g.deny(r.Context(), Action{TraceID: trace, Caller: Identity{SPIFFEID: id}}, errors.New("operator identity required"))
			respond(w, nil, err)
			return
		}
		var req struct {
			KillScope
			Clear bool `json:"clear"`
		}
		if err := readJSON(w, r, &req); err != nil {
			respond(w, nil, err)
			return
		}
		a := Action{TraceID: trace, Caller: Identity{SPIFFEID: id}, Tool: req.Scope}
		decision := "kill"
		if req.Clear {
			decision = "unkill"
		}
		// Stopping must work even if the audit store is down; restoring must be audited first.
		if req.Clear {
			if err := g.record(r.Context(), a, decision, req.Key(), ""); err != nil {
				respond(w, nil, err)
				return
			}
		}
		sub := g.redis.Subscribe(r.Context(), ackChannel)
		defer sub.Close()
		if _, err := sub.Receive(r.Context()); err != nil {
			respond(w, nil, err)
			return
		}
		start := time.Now()
		event, err := ChangeKill(r.Context(), g.redis, req.KillScope, req.Clear)
		if err != nil {
			respond(w, nil, err)
			return
		}
		expected := strings.Split(Env("GATEWAY_REPLICAS", "gateway1,gateway2"), ",")
		acks := map[string]float64{}
		timeout := time.NewTimer(5 * time.Second)
		defer timeout.Stop()
	loop:
		for len(acks) < len(expected) {
			select {
			case msg := <-sub.Channel():
				var ack Ack
				if json.Unmarshal([]byte(msg.Payload), &ack) == nil && ack.ID == event {
					acks[ack.Replica] = float64(time.Since(start).Microseconds()) / 1000
				}
			case <-timeout.C:
				break loop
			case <-r.Context().Done():
				break loop
			}
		}
		elapsed := time.Since(start)
		Metrics.propagation(elapsed)
		detail := fmt.Sprintf("%s event=%s acknowledged=%d/%d elapsed_ms=%.3f", req.Key(), event, len(acks), len(expected), float64(elapsed.Microseconds())/1000)
		auditErr := g.record(context.Background(), a, decision+"-applied", detail, "")
		out := M{"status": decision, "scope": req.Key(), "event_id": event, "trace_id": trace, "ack_ms": acks, "complete": len(acks) >= len(expected)}
		if auditErr != nil {
			out["audit_error"] = auditErr.Error()
		}
		writeJSON(w, 200, out)
	})

	handle("/admin/graduate", func(w http.ResponseWriter, r *http.Request, id, trace string) {
		a := Action{TraceID: trace, Caller: Identity{SPIFFEID: id}}
		if id != OperatorID {
			_, err := g.deny(r.Context(), a, errors.New("operator identity required"))
			respond(w, nil, err)
			return
		}
		var s Signed
		if err := readJSON(w, r, &s); err != nil {
			respond(w, nil, err)
			return
		}
		var m Manifest
		if err := json.Unmarshal(s.Payload, &m); err != nil {
			respond(w, nil, err)
			return
		}
		a.Tool = m.Tool
		a.Caller.Tenant = m.Tenant
		if _, ok := Tools[m.Tool]; !ok || !safeID.MatchString(m.ID) {
			respond(w, nil, errors.New("invalid graduation tool or manifest ID"))
			return
		}
		m, err := EligibleForAutonomy(s, g.release, m.Tenant, m.ModelVersion, m.Tool, time.Now())
		if err != nil {
			_, err = g.deny(r.Context(), a, err)
			respond(w, nil, err)
			return
		}
		if err := g.record(r.Context(), a, "graduation", "manifest="+m.ID+" model="+m.ModelVersion, ""); err != nil {
			respond(w, nil, err)
			return
		}
		n, err := g.redis.Eval(r.Context(), installGrantLua, nil, string(JSON(m)), string(JSON(s))).Int()
		if err == nil && n == 0 {
			err = errors.New("manifest was already used or revoked; issue a new manifest")
		}
		respond(w, M{"status": "graduated", "manifest": m.ID, "model": m.ModelVersion, "tool": m.Tool, "trace_id": trace}, err)
	})

	lookup := func(w http.ResponseWriter, r *http.Request, id string) (Action, error) {
		var req struct {
			ActionID string `json:"action_id"`
		}
		if err := readJSON(w, r, &req); err != nil {
			return Action{}, err
		}
		return g.loadAction(r.Context(), req.ActionID, id)
	}

	handle("/action", func(w http.ResponseWriter, r *http.Request, id, trace string) {
		a, err := lookup(w, r, id)
		if err != nil {
			respond(w, nil, err)
			return
		}
		desc, err := g.temporal.DescribeWorkflowExecution(r.Context(), "soc-"+a.ID, "")
		if err != nil {
			respond(w, nil, err)
			return
		}
		status := desc.WorkflowExecutionInfo.Status.String()
		out := M{"action": a, "workflow_status": status}
		if strings.Contains(status, "Completed") {
			var res ApprovalResult
			if err := g.temporal.GetWorkflow(r.Context(), "soc-"+a.ID, "").Get(r.Context(), &res); err != nil {
				respond(w, nil, err)
				return
			}
			out["result"] = res
		}
		writeJSON(w, 200, out)
	})

	handle("/approve", func(w http.ResponseWriter, r *http.Request, id, trace string) {
		var s Signed
		if err := readJSON(w, r, &s); err != nil {
			respond(w, nil, err)
			return
		}
		var p Approval
		if err := json.Unmarshal(s.Payload, &p); err != nil {
			respond(w, nil, err)
			return
		}
		a := Action{TraceID: trace, Caller: Identity{SPIFFEID: id}}
		fail := func(err error) {
			_, e := g.deny(r.Context(), a, err)
			respond(w, nil, e)
		}
		loaded, err := g.loadAction(r.Context(), p.ActionID, id)
		if err != nil {
			fail(err)
			return
		}
		a = loaded
		if _, err := parseIdentity(id, "analyst"); err != nil || p.Analyst != id {
			fail(errors.New("approval must come from the analyst who signed it"))
			return
		}
		if _, err := VerifyApproval(s, a, g.analysts, time.Now()); err != nil {
			fail(err)
			return
		}
		if err := g.record(r.Context(), a, "approval-received", fmt.Sprintf("approve=%t", p.Approve), id); err != nil {
			respond(w, nil, err)
			return
		}
		err = g.temporal.SignalWorkflow(r.Context(), "soc-"+a.ID, "", "approval", s)
		respond(w, M{"status": "approval_submitted", "action_id": a.ID, "trace_id": a.TraceID}, err)
	})

	handle("/route", func(w http.ResponseWriter, r *http.Request, id, trace string) {
		who, err := ParseAgent(id)
		if err != nil {
			respond(w, nil, err)
			return
		}
		var alert Alert
		if err := readJSON(w, r, &alert); err != nil {
			respond(w, nil, err)
			return
		}
		if !safeID.MatchString(alert.CaseID) {
			respond(w, nil, errors.New("invalid case_id"))
			return
		}
		a := Action{TraceID: trace, Caller: who, Tool: "route_model"}
		tier := ChooseModel(alert)
		if tier != "small" && tier != "large" {
			_, err := g.deny(r.Context(), a, todo(8, "ChooseModel"))
			respond(w, nil, err)
			return
		}
		a.Model = ModelVersion(tier)
		if err := g.controls.Check(r.Context(), who.Tenant, "route_model"); err != nil {
			_, err = g.deny(r.Context(), a, err)
			respond(w, nil, err)
			return
		}
		u := Estimate(tier)
		if err := Charge(r.Context(), g.redis, who.Tenant, alert.CaseID, "route:"+Digest(JSON(alert)), u); err != nil {
			_, err = g.deny(r.Context(), a, err)
			respond(w, nil, err)
			return
		}
		if err := g.redis.Set(r.Context(), "soc:route:"+who.Tenant+":"+alert.CaseID, tier, 24*time.Hour).Err(); err != nil {
			respond(w, nil, err)
			return
		}
		if err := g.record(r.Context(), a, "routed", "tier="+tier, ""); err != nil {
			respond(w, nil, err)
			return
		}
		writeJSON(w, 200, M{"status": "routed", "tier": tier, "model": a.Model, "stub": true,
			"estimated_usage": u, "summary": "Stub triage result; connect a real model server in Lab 3.", "trace_id": trace})
	})

	handle("/admin/state", func(w http.ResponseWriter, r *http.Request, id, trace string) {
		if id != OperatorID {
			respond(w, nil, errors.New("operator identity required"))
			return
		}
		kills, err := LoadKills(r.Context(), g.redis)
		if err != nil {
			respond(w, nil, err)
			return
		}
		grants, err := g.redis.HKeys(r.Context(), "soc:grants").Result()
		parsed := []Manifest{}
		for _, raw := range grants {
			var m Manifest
			json.Unmarshal([]byte(raw), &m)
			parsed = append(parsed, m)
		}
		respond(w, M{"replica": g.replica, "kills": kills, "autonomous_grants": parsed}, err)
	})

	mux.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) { w.Write([]byte("ok\n")) })
	mux.HandleFunc("/metrics", func(w http.ResponseWriter, r *http.Request) {
		id, err := PeerID(r)
		if err != nil || id != OperatorID {
			http.Error(w, "operator identity required", http.StatusForbidden)
			return
		}
		w.Header().Set("Content-Type", "text/plain; version=0.0.4")
		io.Copy(w, bytes.NewReader(Metrics.render(g)))
	})
	return mux
}

func identityHeaders(h http.Header) []string {
	out := []string{}
	for k := range h {
		l := strings.ToLower(k)
		if strings.HasPrefix(l, "x-tenant") || strings.HasPrefix(l, "x-soc") || strings.HasPrefix(l, "x-spiffe") || strings.HasPrefix(l, "x-user") {
			out = append(out, k)
		}
	}
	return out
}

func (g *Gateway) loadAction(ctx context.Context, actionID, caller string) (Action, error) {
	var a Action
	if !safeID.MatchString(actionID) {
		return a, errors.New("invalid action ID")
	}
	b, err := g.redis.Get(ctx, "soc:action:"+actionID).Bytes()
	if err != nil {
		return a, errors.New("action not found")
	}
	if err := json.Unmarshal(b, &a); err != nil {
		return a, err
	}
	if caller == a.Caller.SPIFFEID || caller == OperatorID {
		return a, nil
	}
	if analyst, err := parseIdentity(caller, "analyst"); err == nil && analyst.Tenant == a.Caller.Tenant {
		return a, nil
	}
	return Action{}, errors.New("action not found")
}
