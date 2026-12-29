package soc

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"sync"
	"time"
)

const AnalystA = "spiffe://soc.local/tenant/tenant-a/analyst/alice"
const AnalystB = "spiffe://soc.local/tenant/tenant-b/analyst/bob"

type FGA struct {
	mu    sync.Mutex
	url   string
	store string
	model string
	http  *http.Client
}

func NewFGA(url string) *FGA {
	return &FGA{url: url, http: &http.Client{Timeout: 5 * time.Second}}
}

type M = map[string]any

func (f *FGA) call(ctx context.Context, method, path string, in, out any) error {
	var body io.Reader
	if in != nil {
		body = bytes.NewReader(JSON(in))
	}
	req, err := http.NewRequestWithContext(ctx, method, f.url+path, body)
	if err != nil {
		return err
	}
	req.Header.Set("Content-Type", "application/json")
	resp, err := f.http.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	b, err := io.ReadAll(io.LimitReader(resp.Body, 4<<20))
	if err != nil {
		return err
	}
	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return fmt.Errorf("openfga %s %s: %s: %s", method, path, resp.Status, string(b))
	}
	if out != nil && len(b) > 0 {
		return json.Unmarshal(b, out)
	}
	return nil
}

func BootstrapFGA(ctx context.Context, url string) error {
	f := NewFGA(url)
	var stores struct {
		Stores []struct {
			ID   string `json:"id"`
			Name string `json:"name"`
		} `json:"stores"`
	}
	if err := f.call(ctx, "GET", "/stores?name=soc-lab", nil, &stores); err != nil {
		return err
	}
	store := ""
	for _, s := range stores.Stores {
		if s.Name == "soc-lab" {
			store = s.ID
		}
	}
	if store == "" {
		var created struct {
			ID string `json:"id"`
		}
		if err := f.call(ctx, "POST", "/stores", M{"name": "soc-lab"}, &created); err != nil {
			return err
		}
		store = created.ID
	}
	var models struct {
		Models []struct {
			ID string `json:"id"`
		} `json:"authorization_models"`
	}
	if err := f.call(ctx, "GET", "/stores/"+store+"/authorization-models", nil, &models); err != nil {
		return err
	}
	model := ""
	if len(models.Models) > 0 {
		model = models.Models[0].ID
	} else {
		def := M{
			"schema_version": "1.1",
			"type_definitions": []M{
				{"type": "agent"},
				{
					"type":      "tenant",
					"relations": M{"member": M{"this": M{}}},
					"metadata":  M{"relations": M{"member": M{"directly_related_user_types": []M{{"type": "agent"}}}}},
				},
				{
					"type":      "tool",
					"relations": M{"invoker": M{"this": M{}}},
					"metadata":  M{"relations": M{"invoker": M{"directly_related_user_types": []M{{"type": "agent"}}}}},
				},
				{
					"type": "resource",
					"relations": M{
						"owner":      M{"this": M{}},
						"can_access": M{"tupleToUserset": M{"tupleset": M{"relation": "owner"}, "computedUserset": M{"relation": "member"}}},
					},
					"metadata": M{"relations": M{"owner": M{"directly_related_user_types": []M{{"type": "tenant"}}}}},
				},
			},
		}
		var created struct {
			ID string `json:"authorization_model_id"`
		}
		if err := f.call(ctx, "POST", "/stores/"+store+"/authorization-models", def, &created); err != nil {
			return err
		}
		model = created.ID
	}
	// Read existing tuples so setup can be rerun after a partial start.
	existing := map[string]bool{}
	token := ""
	for {
		var page struct {
			Tuples []struct {
				Key struct {
					User     string `json:"user"`
					Relation string `json:"relation"`
					Object   string `json:"object"`
				} `json:"key"`
			} `json:"tuples"`
			Continuation string `json:"continuation_token"`
		}
		body := M{}
		if token != "" {
			body["continuation_token"] = token
		}
		if err := f.call(ctx, "POST", "/stores/"+store+"/read", body, &page); err != nil {
			return err
		}
		for _, t := range page.Tuples {
			existing[t.Key.User+"|"+t.Key.Relation+"|"+t.Key.Object] = true
		}
		token = page.Continuation
		if token == "" {
			break
		}
	}
	writes := []M{}
	add := func(user, relation, object string) {
		if !existing[user+"|"+relation+"|"+object] {
			writes = append(writes, M{"user": user, "relation": relation, "object": object})
		}
	}
	for _, tenant := range []string{"tenant-a", "tenant-b"} {
		agent := "agent:" + tenant + "-triage"
		add(agent, "member", "tenant:"+tenant)
		for _, tool := range ToolNames {
			add(agent, "invoker", "tool:"+tool)
		}
	}
	for _, r := range Resources {
		add("tenant:"+r.Tenant, "owner", "resource:"+r.ID)
	}
	if len(writes) > 0 {
		return f.call(ctx, "POST", "/stores/"+store+"/write", M{"authorization_model_id": model, "writes": M{"tuple_keys": writes}}, nil)
	}
	return nil
}

func (f *FGA) Check(ctx context.Context, user, relation, object string) (bool, error) {
	f.mu.Lock()
	if f.store == "" || f.model == "" {
		var stores struct {
			Stores []struct {
				ID   string `json:"id"`
				Name string `json:"name"`
			} `json:"stores"`
		}
		if err := f.call(ctx, "GET", "/stores?name=soc-lab", nil, &stores); err != nil {
			f.mu.Unlock()
			return false, err
		}
		for _, s := range stores.Stores {
			if s.Name == "soc-lab" {
				var models struct {
					Models []struct {
						ID string `json:"id"`
					} `json:"authorization_models"`
				}
				if err := f.call(ctx, "GET", "/stores/"+s.ID+"/authorization-models", nil, &models); err != nil {
					f.mu.Unlock()
					return false, err
				}
				if len(models.Models) > 0 {
					f.store, f.model = s.ID, models.Models[0].ID
				}
			}
		}
	}
	store, model := f.store, f.model
	f.mu.Unlock()
	if store == "" {
		return false, errors.New("OpenFGA store soc-lab is not initialized; run make up")
	}
	var result struct {
		Allowed bool `json:"allowed"`
	}
	err := f.call(ctx, "POST", "/stores/"+store+"/check", M{
		"authorization_model_id": model,
		"tuple_key":              M{"user": user, "relation": relation, "object": object},
	}, &result)
	if err != nil {
		// OpenFGA memory storage loses its ID after a restart; rediscover next time.
		f.mu.Lock()
		f.store, f.model = "", ""
		f.mu.Unlock()
	}
	return result.Allowed, err
}
