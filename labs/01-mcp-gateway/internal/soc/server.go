package soc

import (
	"context"
	"crypto/ed25519"
	"fmt"
	"log/slog"
	"net/http"
	"os"
	"path/filepath"
	"time"

	"github.com/redis/go-redis/v9"
	"github.com/spiffe/go-spiffe/v2/workloadapi"
	"go.temporal.io/sdk/client"
	tlog "go.temporal.io/sdk/log"
	"go.temporal.io/sdk/worker"
)

func KeyDir() string  { return Env("KEY_DIR", ".state/keys") }
func DataDir() string { return Env("DATA_DIR", ".state/data") }

func Source(ctx context.Context) (*workloadapi.X509Source, error) {
	c, cancel := context.WithTimeout(ctx, 20*time.Second)
	defer cancel()
	s, err := workloadapi.NewX509Source(c)
	if err != nil {
		return nil, fmt.Errorf("fetch SPIFFE identity: %w", err)
	}
	return s, nil
}

func RunGateway(ctx context.Context) error {
	src, err := Source(ctx)
	if err != nil {
		return err
	}
	defer src.Close()
	svid, err := src.GetX509SVID()
	if err != nil {
		return err
	}
	if svid.ID.String() != GatewayID {
		return fmt.Errorf("gateway received unexpected identity %s", svid.ID)
	}
	replica := Env("REPLICA", "gateway1")
	r := redis.NewClient(&redis.Options{Addr: Env("REDIS_ADDR", "127.0.0.1:6379")})
	defer r.Close()
	key, err := LoadPrivate(KeyDir(), "audit")
	if err != nil {
		return err
	}
	audit, err := OpenAudit(filepath.Join(DataDir(), replica+".jsonl"), key)
	if err != nil {
		return err
	}
	analysts := map[string]ed25519.PublicKey{}
	for id, name := range map[string]string{AnalystA: "analyst-a", AnalystB: "analyst-b"} {
		p, err := LoadPublic(KeyDir(), name)
		if err != nil {
			return err
		}
		analysts[id] = p
	}
	release, err := LoadPublic(KeyDir(), "release")
	if err != nil {
		return err
	}
	temporalLogger := tlog.NewStructuredLogger(slog.New(slog.NewTextHandler(os.Stderr, &slog.HandlerOptions{Level: slog.LevelWarn})))
	var tc client.Client
	for i := 0; i < 30; i++ {
		tc, err = client.Dial(client.Options{HostPort: Env("TEMPORAL_ADDR", "127.0.0.1:7233"), Logger: temporalLogger})
		if err == nil {
			break
		}
		time.Sleep(time.Second)
	}
	if err != nil {
		return fmt.Errorf("connect to Temporal: %w", err)
	}
	defer tc.Close()

	controls := NewControls(r, replica)
	var cerr error
	for i := 0; i < 30; i++ {
		cerr = controls.Start(ctx)
		if cerr == nil {
			break
		}
		time.Sleep(time.Second)
	}
	if cerr != nil {
		return fmt.Errorf("connect to Redis: %w", cerr)
	}
	g := &Gateway{
		replica: replica, redis: r, controls: controls,
		fga:   NewFGA(Env("OPENFGA_URL", "http://127.0.0.1:8080")),
		audit: audit, temporal: tc, backend: TLSClient(src, MockID),
		mockURL:  Env("MOCK_URL", "https://127.0.0.1:8444/mcp"),
		analysts: analysts, release: release,
	}
	w := worker.New(tc, TaskQueue, worker.Options{})
	w.RegisterWorkflow(ApprovalWorkflow)
	w.RegisterActivity(g.ApprovedActivity)
	w.RegisterActivity(g.ExpireActivity)
	if err := w.Start(); err != nil {
		return err
	}
	defer w.Stop()
	addr := Env("LISTEN_ADDR", ":8443")
	slog.Info("gateway ready", "replica", replica, "addr", addr, "spiffe_id", svid.ID.String())
	return ServeTLS(addr, g.Handler(), src)
}

func RunMock(ctx context.Context, open bool) error {
	if open {
		addr := Env("LISTEN_ADDR", "127.0.0.1:8088")
		slog.Info("unprotected synthetic baseline ready", "addr", addr)
		srv := &http.Server{Addr: addr, Handler: NewMock(true).Handler(), ReadHeaderTimeout: 5 * time.Second}
		return srv.ListenAndServe()
	}
	src, err := Source(ctx)
	if err != nil {
		return err
	}
	defer src.Close()
	svid, err := src.GetX509SVID()
	if err != nil {
		return err
	}
	if svid.ID.String() != MockID {
		return fmt.Errorf("mock received unexpected identity %s", svid.ID)
	}
	addr := Env("LISTEN_ADDR", ":8444")
	slog.Info("protected mock ready", "addr", addr, "spiffe_id", svid.ID.String())
	return ServeTLS(addr, NewMock(false).Handler(), src)
}
