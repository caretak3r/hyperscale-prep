package soc

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
)

type Runner struct {
	ctx context.Context
	err error
}

func (d *Runner) run(role string, args ...string) (map[string]any, error) {
	dir := Env("BIN_DIR", "/opt/lab")
	cmd := exec.CommandContext(d.ctx, filepath.Join(dir, role), args...)
	cmd.Env = os.Environ()
	var stdout, stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	err := cmd.Run()
	var out map[string]any
	label := role + " " + strings.Join(args, " ")
	if err != nil {
		msg := strings.TrimSpace(stderr.String())
		if msg == "" {
			msg = err.Error()
		}
		printLine("  %s\n    -> %s\n", label, msg)
		return nil, fmt.Errorf("%s", msg)
	}
	if e := json.Unmarshal(stdout.Bytes(), &out); e != nil {
		return nil, fmt.Errorf("%s: %s", label, stdout.String())
	}
	printLine("  %s\n    -> %s\n", label, string(JSON(out)))
	return out, nil
}

func (d *Runner) fail(format string, args ...any) {
	if d.err == nil {
		d.err = fmt.Errorf(format, args...)
	}
}

func (d *Runner) ok(role string, args ...string) map[string]any {
	out, err := d.run(role, args...)
	if err != nil {
		d.fail("%v", err)
	}
	return out
}

func (d *Runner) denied(contains, role string, args ...string) {
	_, err := d.run(role, args...)
	if err == nil {
		d.fail("expected request to be denied, but it succeeded")
		return
	}
	if !strings.Contains(err.Error(), contains) {
		d.fail("expected denial containing %q, got %q", contains, err.Error())
	}
}

func (d *Runner) clearKills() {
	st := d.ok("operator", "state")
	if st == nil {
		return
	}
	if kills, ok := st["kills"].([]any); ok {
		for _, raw := range kills {
			k := raw.(map[string]any)
			scope, _ := k["scope"].(string)
			value, _ := k["value"].(string)
			d.ok("operator", "unkill", "-scope", scope, "-value", value)
		}
	}
}

func call(tool, resource, caseID string, extra ...string) []string {
	return append([]string{"call", "-tool", tool, "-resource", resource, "-case", caseID}, extra...)
}

func Demo(ctx context.Context, n string) error {
	d := &Runner{ctx: ctx}
	c := "demo" + n + "-" + RandomID()[:8]
	section := func(s string) { fmt.Println("\n=== " + s + " ===") }

	section("Reset kill switches")
	d.clearKills()
	if d.err != nil {
		return d.err
	}

	switch n {
	case "1":
		section("Unprotected baseline")
		d.ok("agent-a", call("isolate_host", "prod-db-tenant-b", c, "-open", "-header-tenant", "tenant-b")...)
		if d.err != nil {
			return d.err
		}

		section("Protected: identity comes from the SVID")
		d.ok("agent-a", "whoami", "-header-tenant", "tenant-b")
		if d.err != nil {
			return d.err
		}
		d.ok("agent-a", call("get_host_metadata", "ws-tenant-a", c)...)
		if d.err != nil {
			return d.err
		}

		section("Protected: cross-tenant request")
		d.denied("cannot access", "agent-a", call("isolate_host", "prod-db-tenant-b", c, "-header-tenant", "tenant-b")...)
		d.denied("operator identity required", "agent-a", "state")
	case "2":
		section("Unprotected baseline: repeated calls all execute")
		for i := 0; i < 4; i++ {
			d.ok("agent-a", call("query_siem", "ws-tenant-a", c, "-open", "-query", "failed logins")...)
			if d.err != nil {
				return d.err
			}
		}
		section("Protected: repeated identical calls open the circuit")
		for i := 0; i < 3; i++ {
			d.ok("agent-a", call("query_siem", "ws-tenant-a", c, "-query", "failed logins")...)
			if d.err != nil {
				return d.err
			}
		}
		d.denied("repeated identical calls", "agent-a", call("query_siem", "ws-tenant-a", c, "-query", "failed logins")...)
		if d.err != nil {
			return d.err
		}

		section("Protected: estimated model cost exhausts a case budget")
		budget := c + "-budget"
		for i := 1; i <= 5; i++ {
			d.ok("agent-a", "route", "-case", budget, "-severity", "high", "-hosts", fmt.Sprint(i))
			if d.err != nil {
				return d.err
			}
		}
		d.denied("budget exceeded", "agent-a", "route", "-case", budget, "-severity", "high", "-hosts", "6")
		if d.err != nil {
			return d.err
		}

		section("Protected: kill switch cancels an in-flight call on two replicas")
		done := make(chan error, 1)
		go func() {
			_, err := d.run("agent-a", call("query_siem", "dc-tenant-a", c+"-slow", "-query", "simulate-slow", "-replica", "2")...)
			done <- err
		}()
		time.Sleep(2 * time.Second)
		k := d.ok("operator", "kill", "-scope", "tool", "-value", "query_siem")
		if k != nil && k["complete"] != true {
			d.fail("not every gateway replica acknowledged the kill")
		}
		select {
		case err := <-done:
			if err == nil {
				d.fail("in-flight call completed despite the kill switch")
			}
		case <-time.After(12 * time.Second):
			d.fail("in-flight call did not stop")
		}
		d.denied("kill switch", "agent-a", call("query_siem", "ws-tenant-a", c+"-after", "-replica", "2")...)
		d.ok("agent-a", call("get_host_metadata", "ws-tenant-a", c+"-other")...)
		d.ok("operator", "unkill", "-scope", "tool", "-value", "query_siem")

		section("Protected: tenant and global kill switches")
		d.ok("operator", "kill", "-scope", "tenant", "-value", "tenant-a")
		d.denied("kill switch", "agent-a", call("get_host_metadata", "ws-tenant-a", c+"-tenant")...)
		d.ok("agent-b", call("get_host_metadata", "prod-db-tenant-b", c+"-tenant")...)
		d.ok("operator", "unkill", "-scope", "tenant", "-value", "tenant-a")
		d.ok("operator", "kill", "-scope", "global")
		d.denied("kill switch", "agent-b", call("get_host_metadata", "prod-db-tenant-b", c+"-global")...)
		d.ok("operator", "unkill", "-scope", "global")
	case "3":
		// Remove leftover demo autonomy so this demo always starts with HITL.
		d.ok("operator", "kill", "-scope", "tool", "-value", "isolate_host")
		d.ok("operator", "unkill", "-scope", "tool", "-value", "isolate_host")
		if d.err != nil {
			return d.err
		}

		section("Unprotected baseline")
		d.ok("agent-a", call("isolate_host", "dc-tenant-a", c, "-open")...)
		if d.err != nil {
			return d.err
		}

		section("Protected: high-risk action waits for an analyst")
		p := d.ok("agent-a", call("isolate_host", "dc-tenant-a", c)...)
		if d.err != nil {
			return d.err
		}
		if p["status"] != "pending_approval" {
			return fmt.Errorf("expected pending_approval, got %v", p)
		}
		id, _ := p["action_id"].(string)
		time.Sleep(300 * time.Millisecond)
		st := d.ok("analyst-a", "action", "-id", id)
		if st != nil && !strings.Contains(fmt.Sprint(st["workflow_status"]), "Running") {
			d.fail("workflow should still be waiting")
		}
		d.denied("action not found", "analyst-b", "approve", "-id", id)
		d.denied("does not match", "analyst-a", "approve", "-id", id, "-alter")
		d.denied("expired", "analyst-a", "approve", "-id", id, "-expired")
		if d.err != nil {
			return d.err
		}

		section("Protected: matching signed approval executes the action")
		res := d.ok("analyst-a", "approve", "-id", id)
		if res != nil {
			r, _ := res["result"].(map[string]any)
			if r == nil || r["status"] != "executed" {
				d.fail("approved action did not execute")
			}
		}
		if d.err != nil {
			return d.err
		}

		section("Protected: modifying a copy of the audit log is detected")
		d.ok("operator", "audit-integrity")
	case "autonomy":
		section("Insufficient evidence is rejected")
		d.denied("99%", "operator", "graduate", "-tool", "isolate_host", "-weak")
		if d.err != nil {
			return d.err
		}
		section("Signed evidence graduates one model and tool")
		d.ok("operator", "graduate", "-tool", "isolate_host")
		if d.err != nil {
			return d.err
		}
		res := d.ok("agent-a", call("isolate_host", "ws-tenant-a", c)...)
		if res != nil && res["status"] != "executed" {
			d.fail("graduated action should execute automatically")
		}
		section("A kill switch removes autonomy permanently for that manifest")
		d.ok("operator", "kill", "-scope", "tool", "-value", "isolate_host")
		d.ok("operator", "unkill", "-scope", "tool", "-value", "isolate_host")
		p := d.ok("agent-a", call("isolate_host", "dc-tenant-a", c)...)
		if p != nil {
			if p["status"] != "pending_approval" {
				d.fail("demoted action should require approval")
			} else if id, ok := p["action_id"].(string); ok {
				d.ok("analyst-a", "approve", "-id", id, "-reject")
			}
		}
	default:
		fmt.Fprintln(os.Stderr, "usage: demo 1|2|3|autonomy")
		return fmt.Errorf("unknown demo %q", n)
	}
	if d.err == nil {
		fmt.Printf("\nPASS: demo %s\n", n)
	}
	return d.err
}
