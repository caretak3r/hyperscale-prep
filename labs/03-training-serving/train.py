import argparse
import json
import os
import random
import shutil
import signal
import sys
import time
from pathlib import Path

from data import REVISIONS, STATE, STUDENT, TEACHER, file_hash, implementation, read_rows, write_rows
from sandbox import Sandbox

MAX_LEN = 384
MAX_NEW = 96


def load_model(base, adapter=None):
    import unsloth  # Unsloth should be imported before transformers.
    import torch
    from unsloth import FastLanguageModel

    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU not available. Unit tests and make reward-demo run on CPU.")
    kwargs = {}
    if base in REVISIONS:
        kwargs["revision"] = REVISIONS[base]
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=base,
        max_seq_length=MAX_LEN,
        dtype=torch.bfloat16,
        load_in_4bit=True,
        trust_remote_code=False,
        **kwargs,
    )
    model = FastLanguageModel.get_peft_model(
        model,
        r=8,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        lora_alpha=16,
        lora_dropout=0,
        bias="none",
        use_gradient_checkpointing="unsloth",
        random_state=3407,
    )
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    if adapter:
        from peft import get_peft_model_state_dict, set_peft_model_state_dict
        from safetensors.torch import load_file

        adapter = Path(adapter)
        meta = json.loads((adapter / "run.json").read_text())
        if meta["base"] != base:
            raise SystemExit(f"Adapter was trained on {meta['base']}, not {base}")
        weights = load_file(str(adapter / "adapter_model.safetensors"))
        current = get_peft_model_state_dict(model)
        if set(weights) != set(current):
            raise SystemExit("Saved adapter parameters do not match the loaded model")
        set_peft_model_state_dict(model, weights)
    return model, tokenizer


def prompt_ids(tokenizer, row):
    text = tokenizer.apply_chat_template(
        [{"role": "user", "content": row["prompt"]}],
        tokenize=False,
        add_generation_prompt=True,
    )
    return tokenizer(text, add_special_tokens=False)["input_ids"]


def generate(model, tokenizer, row, count=1, sample=False):
    import torch
    from unsloth import FastLanguageModel

    FastLanguageModel.for_inference(model)
    ids = prompt_ids(tokenizer, row)
    inputs = torch.tensor([ids], device="cuda")
    kwargs = dict(
        input_ids=inputs,
        attention_mask=torch.ones_like(inputs),
        max_new_tokens=MAX_NEW,
        do_sample=sample,
        num_return_sequences=count,
        pad_token_id=tokenizer.pad_token_id,
        eos_token_id=tokenizer.eos_token_id,
    )
    if sample:
        kwargs.update(temperature=1.0, top_p=0.95)
    with torch.no_grad():
        output = model.generate(**kwargs)
    result = []
    for seq in output:
        tokens = seq[len(ids):].tolist()
        if tokenizer.eos_token_id in tokens:
            tokens = tokens[:tokens.index(tokenizer.eos_token_id) + 1]
        text = tokenizer.decode(tokens, skip_special_tokens=True)
        result.append((text, tokens))
    return result


def token_loss(model, tokenizer, row, completion):
    import torch
    p = prompt_ids(tokenizer, row)
    if len(p) + len(completion) > MAX_LEN:
        raise ValueError(f"example {row['id']} exceeds {MAX_LEN} tokens")
    labels = implementation().completion_labels(p, completion)
    ids = torch.tensor([p + completion], device="cuda")
    return model(
        input_ids=ids,
        attention_mask=torch.ones_like(ids),
        labels=torch.tensor([labels], device="cuda"),
    ).loss


def latest(run):
    pointer = Path(run) / "latest"
    if not pointer.exists():
        raise SystemExit(f"No checkpoint in {run}")
    return Path(run) / pointer.read_text().strip()


def save_checkpoint(run, step, model, tokenizer, optimizer, config):
    import torch

    run = Path(run)
    name = f"checkpoint-{step}"
    temp = run / (name + ".tmp")
    final = run / name
    shutil.rmtree(temp, ignore_errors=True)
    temp.mkdir(parents=True)
    model.save_pretrained(str(temp), safe_serialization=True)
    tokenizer.save_pretrained(str(temp))
    torch.save({
        "optimizer": optimizer.state_dict(),
        "python_rng": random.getstate(),
        "torch_rng": torch.get_rng_state(),
        "cuda_rng": torch.cuda.get_rng_state_all(),
    }, temp / "optimizer.pt")
    (temp / "run.json").write_text(json.dumps({**config, "step": step}, indent=2))
    shutil.rmtree(final, ignore_errors=True)
    temp.rename(final)
    pointer = run / "latest.tmp"
    pointer.write_text(name)
    pointer.replace(run / "latest")


def log(run, event):
    event = {"time": time.time(), **event}
    print(json.dumps(event), flush=True)
    with (Path(run) / "events.jsonl").open("a") as f:
        f.write(json.dumps(event) + "\n")


def train(args):
    import unsloth  # noqa: F401
    import torch
    from unsloth import FastLanguageModel

    run = STATE / "runs" / args.name
    base = args.base or (STUDENT if args.stage == "distill" else TEACHER)
    data_path = Path(args.data) if args.data else STATE / (
        "rl.jsonl" if args.stage == "rl" else "distill.jsonl" if args.stage == "distill" else "train.jsonl"
    )
    rows = read_rows(data_path)
    if not rows:
        raise SystemExit("No training rows. Check the teacher evaluation and distillation output.")
    if any(r["split"] == "test" for r in rows):
        raise SystemExit("Test data cannot be used for training.")

    lr = args.lr or (1e-5 if args.stage == "rl" else 2e-4)
    config = {
        "base": base, "stage": args.stage, "data": str(data_path),
        "data_sha256": file_hash(data_path), "lr": lr,
        "reward": args.reward, "group": args.group, "init": args.init,
    }
    start = 0
    adapter = Path(args.init) if args.init else None
    if args.resume:
        adapter = latest(run)
        saved = json.loads((adapter / "run.json").read_text())
        start = saved.pop("step")
        saved.pop("base_revision", None)
        if saved != config:
            raise SystemExit(f"Resume configuration differs from checkpoint.\nSaved: {saved}\nCurrent: {config}")
    elif run.exists() and any(run.iterdir()):
        raise SystemExit(f"{run} already exists. Use --resume or choose another --name.")

    random.seed(3407)
    torch.manual_seed(3407)
    model, tokenizer = load_model(base, adapter)
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=lr)
    if args.resume:
        state = torch.load(adapter / "optimizer.pt", map_location="cpu", weights_only=True)
        optimizer.load_state_dict(state["optimizer"])
        random.setstate(state["python_rng"])
        torch.set_rng_state(state["torch_rng"])
        torch.cuda.set_rng_state_all(state["cuda_rng"])

    run.mkdir(parents=True, exist_ok=True)
    stopped = {"value": False}

    def on_signal(signum, frame):
        stopped["value"] = True
        print("Stop requested; saving after the current optimizer step.", flush=True)

    old_handlers = {s: signal.signal(s, on_signal) for s in (signal.SIGINT, signal.SIGTERM)}
    sandbox = None
    impl = implementation()
    torch.cuda.reset_peak_memory_stats()
    began = time.perf_counter()
    step = start
    try:
        if args.stage == "rl":
            sandbox = Sandbox().__enter__()
        print(f"Starting {args.stage} at step {start}; target={args.steps}; base={base}", flush=True)
        while step < args.steps:
            row = rows[step % len(rows)]
            optimizer.zero_grad(set_to_none=True)
            info = {}
            total_loss = 0.0
            if args.stage == "rl":
                samples = generate(model, tokenizer, row, count=args.group, sample=True)
                outputs = [s[0] for s in samples]
                rewards = sandbox.verify(outputs, [row["expected"]] * len(outputs), mode=args.reward)
                strict = sandbox.verify(outputs, [row["expected"]] * len(outputs), mode="strict")
                advantages = impl.group_advantages(rewards)
                FastLanguageModel.for_training(model)
                for (_, tokens), adv in zip(samples, advantages):
                    if adv == 0 or not tokens:
                        continue
                    loss = token_loss(model, tokenizer, row, tokens) * adv / len(samples)
                    loss.backward()
                    total_loss += float(loss.detach())
                info = {"rewards": rewards, "strict_rewards": strict, "outputs": outputs}
            else:
                FastLanguageModel.for_training(model)
                completion = tokenizer(row["target"], add_special_tokens=False)["input_ids"] + [tokenizer.eos_token_id]
                loss = token_loss(model, tokenizer, row, completion)
                loss.backward()
                total_loss = float(loss.detach())

            torch.nn.utils.clip_grad_norm_(params, 1.0)
            if any(p.grad is not None for p in params):
                optimizer.step()
            step += 1
            log(run, {
                "event": "step", "step": step, "id": row["id"], "loss": round(total_loss, 6),
                "peak_gpu_gib": round(torch.cuda.max_memory_allocated() / 1024**3, 3), **info,
            })
            if step % args.save_every == 0 or step == args.steps or stopped["value"] or step == args.stop_after:
                save_checkpoint(run, step, model, tokenizer, optimizer, config)
                print(f"Saved checkpoint at step {step}", flush=True)
            if stopped["value"] or step == args.stop_after:
                break
    finally:
        if sandbox:
            sandbox.__exit__(None, None, None)
        for s, handler in old_handlers.items():
            signal.signal(s, handler)

    elapsed = time.perf_counter() - began
    log(run, {"event": "exit", "step": step, "elapsed_seconds": elapsed})


def evaluate(args):
    model, tokenizer = load_model(args.base, args.adapter)
    path = args.data or str(STATE / "test.jsonl")
    rows = read_rows(path)
    if args.limit:
        rows = rows[:args.limit]
    outputs = []
    for row in rows:
        text, _ = generate(model, tokenizer, row)[0]
        outputs.append({**row, "output": text})
    with Sandbox() as verifier:
        rewards = verifier.verify([r["output"] for r in outputs], [r["expected"] for r in outputs])
    for row, reward in zip(outputs, rewards):
        row["correct"] = reward == 1.0
    if args.distill:
        selected = implementation().select_distillation(outputs, rewards)
        write_rows(STATE / "distill.jsonl", selected)
        print(f"Saved {len(selected)} verified teacher outputs to .state/distill.jsonl")
    out = STATE / f"eval-{args.name}.json"
    summary = {
        "base": args.base, "adapter": args.adapter, "data": path,
        "total": len(rows), "correct": int(sum(rewards)),
        "accuracy": sum(rewards) / len(rows) if rows else 0,
        "results": outputs,
    }
    out.write_text(json.dumps(summary, indent=2))
    print(f"{args.name}: {int(sum(rewards))}/{len(rows)} correct; saved {out}")


def export(args):
    adapter = Path(args.adapter)
    base = json.loads((adapter / "run.json").read_text())["base"]
    model, tokenizer = load_model(base, adapter)
    target = Path(args.output)
    target.mkdir(parents=True, exist_ok=True)
    model.save_pretrained_merged(str(target), tokenizer, save_method="merged_16bit")
    tokenizer.save_pretrained(str(target))
    (target / "lab-provenance.json").write_text(json.dumps({
        "base": base, "base_revision": REVISIONS.get(base),
        "adapter": str(adapter),
        "adapter_sha256": file_hash(adapter / "adapter_model.safetensors"),
    }, indent=2))
    print(f"Exported merged model to {target}")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    t = sub.add_parser("train")
    t.add_argument("--stage", choices=["sft", "rl", "distill"], required=True)
    t.add_argument("--name", required=True)
    t.add_argument("--base")
    t.add_argument("--data")
    t.add_argument("--init")
    t.add_argument("--steps", type=int, default=60)
    t.add_argument("--lr", type=float)
    t.add_argument("--save-every", type=int, default=5)
    t.add_argument("--stop-after", type=int, default=0)
    t.add_argument("--resume", action="store_true")
    t.add_argument("--reward", choices=["weak", "strict"], default="strict")
    t.add_argument("--group", type=int, default=4)

    e = sub.add_parser("evaluate")
    e.add_argument("--base", default=TEACHER)
    e.add_argument("--adapter")
    e.add_argument("--data")
    e.add_argument("--name", required=True)
    e.add_argument("--limit", type=int, default=0)
    e.add_argument("--distill", action="store_true")

    x = sub.add_parser("export")
    x.add_argument("--adapter", required=True)
    x.add_argument("--output", default=".state/merged")

    s = sub.add_parser("latest")
    s.add_argument("name")
    args = p.parse_args()
    try:
        if args.command == "train":
            if args.save_every < 1 or args.steps < 1 or args.group < 2:
                p.error("steps and save interval must be positive; group must be at least 2")
            train(args)
        elif args.command == "evaluate":
            evaluate(args)
        elif args.command == "export":
            export(args)
        else:
            print(latest(STATE / "runs" / args.name))
    except NotImplementedError as e:
        raise SystemExit(str(e))


if __name__ == "__main__":
    main()
