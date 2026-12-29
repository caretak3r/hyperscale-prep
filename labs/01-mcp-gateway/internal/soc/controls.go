package soc

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"sort"
	"strings"
	"sync"
	"time"

	"github.com/redis/go-redis/v9"
)

const killChannel = "soc:kill-events"
const ackChannel = "soc:kill-acks"

type KillEvent struct {
	ID    string    `json:"id"`
	Scope KillScope `json:"scope"`
	Clear bool      `json:"clear"`
}

type Ack struct {
	ID      string `json:"id"`
	Replica string `json:"replica"`
}

type inflight struct {
	tenant string
	tool   string
	cancel context.CancelFunc
}

type Controls struct {
	r       *redis.Client
	replica string

	syncMu sync.Mutex
	mu     sync.Mutex
	kills  []KillScope
	ready  bool
	active map[string]inflight
}

func NewControls(r *redis.Client, replica string) *Controls {
	return &Controls{r: r, replica: replica, active: map[string]inflight{}}
}

func ValidateKill(k KillScope) error {
	switch k.Scope {
	case "global":
		if k.Value == "" {
			return nil
		}
	case "tenant":
		if safeID.MatchString(k.Value) {
			return nil
		}
	case "tool":
		if _, ok := Tools[k.Value]; ok {
			return nil
		}
	}
	return fmt.Errorf("invalid kill scope: %+v", k)
}

// Persist the change, revoke matching autonomy grants, and publish atomically.
const setKillLua = `
local scope, value, key, clear = ARGV[1], ARGV[2], ARGV[3], ARGV[4]
if clear == "1" then
  redis.call("HDEL", "soc:kills", key)
else
  redis.call("HSET", "soc:kills", key, ARGV[5])
  local grants = redis.call("HGETALL", "soc:grants")
  for i = 1, #grants, 2 do
    local m = cjson.decode(grants[i])
    local match = scope == "global" or (scope == "tenant" and m.tenant == value) or (scope == "tool" and m.tool == value)
    if match then
      redis.call("SADD", "soc:revoked", m.id)
      redis.call("HDEL", "soc:grants", grants[i])
    end
  end
end
redis.call("PUBLISH", "soc:kill-events", ARGV[6])
return 1
`

func ChangeKill(ctx context.Context, r *redis.Client, k KillScope, clear bool) (string, error) {
	if err := ValidateKill(k); err != nil {
		return "", err
	}
	ev := KillEvent{ID: RandomID(), Scope: k, Clear: clear}
	c := "0"
	if clear {
		c = "1"
	}
	err := r.Eval(ctx, setKillLua, nil, k.Scope, k.Value, k.Key(), c, string(JSON(k)), string(JSON(ev))).Err()
	return ev.ID, err
}

func LoadKills(ctx context.Context, r *redis.Client) ([]KillScope, error) {
	m, err := r.HGetAll(ctx, "soc:kills").Result()
	if err != nil {
		return nil, err
	}
	keys := make([]string, 0, len(m))
	for k := range m {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	var out []KillScope
	for _, k := range keys {
		var s KillScope
		if err := json.Unmarshal([]byte(m[k]), &s); err != nil {
			return nil, err
		}
		out = append(out, s)
	}
	return out, nil
}

func (c *Controls) refresh(ctx context.Context) error {
	c.syncMu.Lock()
	defer c.syncMu.Unlock()
	kills, err := LoadKills(ctx, c.r)
	c.mu.Lock()
	defer c.mu.Unlock()
	if err != nil {
		c.ready = false
		for _, f := range c.active {
			f.cancel()
		}
		return err
	}
	c.kills = kills
	c.ready = true
	for _, f := range c.active {
		for _, k := range kills {
			if KillMatches(k, f.tenant, f.tool) {
				f.cancel()
			}
		}
	}
	return nil
}

func (c *Controls) Start(ctx context.Context) error {
	sub := c.r.Subscribe(ctx, killChannel)
	if _, err := sub.Receive(ctx); err != nil {
		sub.Close()
		return err
	}
	if err := c.refresh(ctx); err != nil {
		sub.Close()
		return err
	}
	go func() {
		defer sub.Close()
		ch := sub.Channel()
		tick := time.NewTicker(time.Second)
		defer tick.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case msg, ok := <-ch:
				if !ok {
					return
				}
				start := time.Now()
				var ev KillEvent
				if err := json.Unmarshal([]byte(msg.Payload), &ev); err != nil {
					continue
				}
				err := c.refresh(ctx)
				if err != nil {
					slog.Error("kill refresh failed", "error", err)
					continue
				}
				slog.Info("kill state updated", "replica", c.replica, "scope", ev.Scope.Key(), "clear", ev.Clear, "event_id", ev.ID, "apply_ms", float64(time.Since(start).Microseconds())/1000)
				c.r.Publish(ctx, ackChannel, string(JSON(Ack{ID: ev.ID, Replica: c.replica})))
			case <-tick.C:
				if err := c.refresh(ctx); err != nil {
					slog.Error("kill state unavailable; failing closed", "error", err)
				}
			}
		}
	}()
	return nil
}

func (c *Controls) checkLocked(tenant, tool string) error {
	if !c.ready {
		return errors.New("kill switch state unavailable; denying request")
	}
	for _, k := range c.kills {
		if KillMatches(k, tenant, tool) {
			return fmt.Errorf("killed by %s kill switch", k.Key())
		}
	}
	return nil
}

func (c *Controls) Check(ctx context.Context, tenant, tool string) error {
	// Read durable state too, so a request never depends only on message delivery.
	kills, err := LoadKills(ctx, c.r)
	if err != nil {
		return fmt.Errorf("kill switch state unavailable: %w", err)
	}
	for _, k := range kills {
		if KillMatches(k, tenant, tool) {
			return fmt.Errorf("killed by %s kill switch", k.Key())
		}
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.checkLocked(tenant, tool)
}

func (c *Controls) Track(ctx context.Context, tenant, tool string) (context.Context, func(), error) {
	c.mu.Lock()
	id := RandomID()
	child, cancel := context.WithCancel(ctx)
	c.active[id] = inflight{tenant: tenant, tool: tool, cancel: cancel}
	c.mu.Unlock()
	done := func() {
		c.mu.Lock()
		delete(c.active, id)
		c.mu.Unlock()
		cancel()
	}
	if err := c.Check(child, tenant, tool); err != nil {
		done()
		return nil, nil, err
	}
	return child, done, nil
}

func caseKey(tenant, caseID string) string {
	return "soc:case:" + tenant + ":" + caseID
}

func Charge(ctx context.Context, r *redis.Client, tenant, caseID, fingerprint string, u Usage) error {
	key := caseKey(tenant, caseID)
	for attempt := 0; attempt < 20; attempt++ {
		var decision error
		err := r.Watch(ctx, func(tx *redis.Tx) error {
			var st CaseState
			b, err := tx.Get(ctx, key).Bytes()
			if err != nil && !errors.Is(err, redis.Nil) {
				return err
			}
			if len(b) > 0 {
				if err := json.Unmarshal(b, &st); err != nil {
					return err
				}
			}
			if st.Repeats == nil {
				st.Repeats = map[string]int{}
			}
			decision = BreakerStep(&st, fingerprint, u, DefaultLimits)
			if decision != nil && strings.Contains(decision.Error(), "TODO ") {
				return nil
			}
			_, err = tx.TxPipelined(ctx, func(p redis.Pipeliner) error {
				p.Set(ctx, key, JSON(st), 24*time.Hour)
				return nil
			})
			return err
		}, key)
		if errors.Is(err, redis.TxFailedErr) {
			continue
		}
		if err != nil {
			return fmt.Errorf("circuit breaker storage: %w", err)
		}
		return decision
	}
	return errors.New("circuit breaker is busy; denying request")
}

func ModelVersion(tier string) string {
	if tier == "large" {
		return Env("LARGE_MODEL_VERSION", "soc-large-v1")
	}
	return Env("SMALL_MODEL_VERSION", "soc-small-v1")
}

func Estimate(tier string) Usage {
	// Fixed synthetic values for learning. Replace with measured usage in Lab 3.
	if tier == "large" {
		return Usage{Tokens: 1000, CostMicros: 1000}
	}
	return Usage{Tokens: 200, CostMicros: 100}
}
