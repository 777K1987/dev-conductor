#!/usr/bin/env python3
"""Dev Conductor 原生确定性触发钩子（SessionStart / PreInvocation）。

模式 1（精准续接 + 持续超短锚定）：
- 新项目需显式口令开机（/project-conductor / 用总控），排除纯问句与非研发业务误触发。
- 一旦工作区存在 docs/dev/（含 1 层子目录）、.dev-conductor 标记或同会话已激活，
  首轮/压缩恢复注入完整唤醒指令，后续每轮新输入注入 1 行 ~40 字超短持续锚点；
  同一上下文连续 >=8 轮、累计 >=25 步调用或活跃日志 >=250KB 时自动提醒落盘 PROGRESS.md 后开新会话。
- 任何异常均静默输出 {} 并以 0 退出，绝不阻塞主对话。
"""

import hashlib
import json
import os
import re
import sys
import uuid
sys.dont_write_bytecode = True
import gate
import time
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILL_PATH = str(PLUGIN_ROOT / "skills" / "project-conductor" / "SKILL.md")
LEDGER_FILES = ("STATE.json", "SPEC.md", "ARCHITECTURE.md", "PLAN.md", "PROGRESS.md", "DESIGN.md")
MARKER_FILE = ".dev-conductor"
LONG_CONTEXT_TURN_THRESHOLD = 8
LONG_CONTEXT_STEP_THRESHOLD = 25
LONG_CONTEXT_TRANSCRIPT_BYTES = 250 * 1024
SKIP_SUBDIRS = {
    "node_modules", "dist", "build", ".next", ".cache",
    "__pycache__", ".venv", "venv", "coverage", ".git",
}
MAX_TRANSCRIPT_BYTES = 20 * 1024 * 1024

EXIT_RE = re.compile(
    r"(?<!不要)(?<!请勿)(退出|不要启用|关闭|停用|禁用|取消|不用|不要用|不想用|别用|不再用|不要使用|不想使用|别使用|停止使用|不再使用)\s*(项目研发)?(总控(?!制|台|器|室)|project-conductor|dev-conductor)",
    re.IGNORECASE,
)
BYPASS_RE = re.compile(r"(直接改|跳过总控|跳过流程|不走流程|不用走流程)")
SLASH_ON_RE = re.compile(r"(?:^|\s)/project-conductor(?:\s|$)", re.IGNORECASE)
EXPLICIT_ON_RE = re.compile(
    r"(\bproject-conductor\b|"
    r"(?<![没未不别勿非问])(?<!没有)(?<!不要)(?<!不想)(?<!不再)(?<!停止)"
    r"(?:(?:使用|(?<!使)用|启动|开启|打开|走|进入|切换)\s*(?:项目研发)?总控|总控模式))",
    re.IGNORECASE,
)
META_QUESTION_RE = re.compile(
    r"(调用|有没有|是否|怎么|为啥|为什么|能不能|算不算|刚刚|最近).{0,16}(总控|project-conductor)|"
    r"(总控|project-conductor).{0,12}(吗|呢|？|\?|怎么用|是什么|在哪|生效了|触发了)",
    re.IGNORECASE,
)
def load_non_dev_regex() -> re.Pattern | None:
    """从环境变量或本机私有配置文件加载可选的非研发静默排除规则（不入库）。"""
    parts: list[str] = []

    env_pat = os.environ.get("DEV_CONDUCTOR_NON_DEV_REGEX", "").strip()
    if env_pat:
        try:
            re.compile(env_pat, re.IGNORECASE)
            parts.append(f"(?:{env_pat})")
        except re.error:
            pass

    candidates: list[Path] = []
    plugin_data = os.environ.get("PLUGIN_DATA", "").strip()
    if plugin_data:
        candidates.append(Path(plugin_data) / "non-dev-keywords.txt")
    candidates.append(Path.home() / ".config" / "dev-conductor" / "non-dev-keywords.txt")

    for cfg_path in candidates:
        if not cfg_path.is_file() or cfg_path.is_symlink():
            continue
        try:
            raw = cfg_path.read_bytes()[:16384].decode("utf-8", errors="replace")
            for line in raw.splitlines():
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                if s.startswith("re:"):
                    pat = s[3:].strip()
                    if pat:
                        try:
                            re.compile(pat, re.IGNORECASE)
                            parts.append(f"(?:{pat})")
                        except re.error:
                            pass
                else:
                    parts.append(re.escape(s))
        except Exception:
            pass

    if not parts:
        return None
    try:
        return re.compile("|".join(parts), re.IGNORECASE)
    except re.error:
        return None


def is_explicit_on(user_input: str) -> bool:
    if re.match(r"^(?:@|请)?总控[，,、:：！!\s]", user_input):
        return True
    if SLASH_ON_RE.search(user_input):
        return True
    if EXIT_RE.search(user_input) or META_QUESTION_RE.search(user_input):
        return False
    return bool(EXPLICIT_ON_RE.search(user_input) or re.match(
        r"^(?:@|请|呼叫|唤醒|请帮我|帮我|麻烦|启用|叫)?总控(?!制|器|室|台|中心|开关)", user_input))


def emit_json(obj: dict) -> None:
    data = (json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8")
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()


def inject_msg(text: str) -> dict:
    return {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}


def build_budget_warning(turns: int, steps_since_cp: int = 0, bytes_since_cp: int = 0) -> str:
    reasons: list[str] = []
    if turns >= LONG_CONTEXT_TURN_THRESHOLD:
        reasons.append(f"已连续 {turns} 轮")
    if steps_since_cp >= LONG_CONTEXT_STEP_THRESHOLD:
        reasons.append(f"累计 {steps_since_cp} 步调用")
    if bytes_since_cp >= LONG_CONTEXT_TRANSCRIPT_BYTES:
        reasons.append(f"活跃日志约 {bytes_since_cp // 1024}KB")
    if not reasons:
        return ""
    return f"（当前会话{' / '.join(reasons)}，上下文已重，本任务落盘 PROGRESS.md 后请优先开新会话防失忆省额度）"


def build_micro_anchor(turns: int, steps_since_cp: int = 0, bytes_since_cp: int = 0) -> str:
    base = (
        "[dev-conductor 持续生效] 请守三档分流；遇新项目/新功能/UI大改必先亮路线图、"
        "走单问/开源调研/工具推荐/原型确认，执行 gate.py check 和 AC 对账（纯问答/直接改放行）。"
    )
    return base + build_budget_warning(turns, steps_since_cp, bytes_since_cp)


def get_state_path(payload: dict) -> Path:
    base = os.environ.get("PLUGIN_DATA")
    if base:
        state_dir = Path(base) / "hook-state"
    else:
        state_dir = Path(__file__).resolve().parent / "hook-state"
    state_dir.mkdir(parents=True, exist_ok=True)
    raw_cid = str(payload.get("conversationId") or payload.get("cascadeId") or payload.get("session_id") or "").strip()
    if not raw_cid:
        raise ValueError("missing session id")
    safe_cid = hashlib.sha256(raw_cid.encode()).hexdigest()
    return state_dir / f"{safe_cid}.json"


def load_state(state_path: Path) -> dict:
    default_state = {
        "active": False,
        "explicitDisabled": False,
        "reason": "",
        "lastInjectedHash": "",
        "lastCompactionCount": 0,
        "promptedInCurrentContext": False,
        "bypassedLastTurn": False,
        "turnsInCurrentContext": 0,
        "updatedAt": 0,
    }
    if state_path.is_file() and not state_path.is_symlink():
        try:
            data = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for k, v in default_state.items():
                    data.setdefault(k, v)
                return data
        except Exception:
            pass
    # Carry forward the previous Codex marker only until this session writes v4 state.
    if not state_path.exists() and (state_path.parent.parent / "sessions" / state_path.stem).is_file():
        default_state["active"] = True
    return default_state


def save_state(state_path: Path, state: dict) -> None:
    state["updatedAt"] = int(time.time())
    tmp = state_path.with_name(f"{state_path.name}.tmp-{os.getpid()}")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, state_path)


class AmbiguousProject(ValueError):
    pass


def find_dev_ledgers(payload: dict) -> tuple[str | None, list[str], str]:
    paths = payload.get("workspacePaths") or []
    cwd = payload.get("cwd")
    roots = ([Path(cwd)] if cwd else []) + [Path(x) for x in paths if x]
    matches = {}

    def probe(root, prefix=""):
        base = gate.ledger(root)
        files = [file for file in LEDGER_FILES if (base / file).is_file()]
        marked = (root / MARKER_FILE).is_file()
        if files or marked:
            label = (MARKER_FILE + " -> " if marked else "") + base.relative_to(root).as_posix()
            matches[root] = (str(root), files, prefix + label)

    for root in roots:
        probe(root.resolve())
        if matches and cwd and root == Path(cwd):
            return next(iter(matches.values()))
    if not matches:
        for root in roots:
            if not root.is_dir():
                continue
            for child in root.resolve().iterdir():
                if child.name.startswith(".") or child.name in SKIP_SUBDIRS or child.is_symlink():
                    continue
                if child.is_dir() and child.resolve().parent == root.resolve():
                    probe(child, child.name + "/")
    if len(matches) > 1:
        raise AmbiguousProject()
    return next(iter(matches.values()), (None, [], ""))


def inspect_transcript(payload: dict) -> tuple[int, int, int]:
    tp = str(payload.get("transcriptPath") or "").strip()
    if not tp:
        return 0, 0, 0
    path = Path(tp)
    if not path.is_file() or path.is_symlink():
        return 0, 0, 0
    try:
        if path.stat().st_size > MAX_TRANSCRIPT_BYTES:
            return 0, 0, 0
        compactions = 0
        steps_since_cp = 0
        bytes_since_cp = 0
        with path.open("rb") as f:
            for raw_line in f:
                if any(tag in raw_line for tag in (b'"CHECKPOINT"', b'"CONTEXT_COMPACTION"', b'"compacted"')):
                    try:
                        obj = json.loads(raw_line.decode("utf-8", errors="replace"))
                        if obj.get("type") in ("CHECKPOINT", "CONTEXT_COMPACTION", "compacted"):
                            compactions += 1
                            steps_since_cp = 0
                            bytes_since_cp = 0
                            continue
                    except Exception:
                        pass
                bytes_since_cp += len(raw_line)
                if b'"PLANNER_RESPONSE"' in raw_line:
                    try:
                        obj = json.loads(raw_line.decode("utf-8", errors="replace"))
                        if obj.get("type") == "PLANNER_RESPONSE":
                            steps_since_cp += 1
                    except Exception:
                        pass
        return compactions, steps_since_cp, bytes_since_cp
    except Exception:
        return 0, 0, 0


def count_compactions(payload: dict) -> int:
    return inspect_transcript(payload)[0]


def handle_session_start(payload: dict, state_path: Path, state: dict) -> dict:
    if state.get("explicitDisabled"):
        return {}
    ledger_root, ledger_files, ledger_label = find_dev_ledgers(payload)
    if not ledger_root:
        return {}
    state["active"] = True
    state["reason"] = "workspace_ledger"
    state["promptedInCurrentContext"] = True
    state["bypassedLastTurn"] = False
    state["turnsInCurrentContext"] = 0
    state["lastCompactionCount"] = count_compactions(payload)
    save_state(state_path, state)
    loc_desc = f"{ledger_label}：{', '.join(ledger_files)}" if ledger_files else f"{ledger_label} 项目绑定标记"
    return inject_msg(
        f"[dev-conductor 自动续接就绪] 检测到工作区存在总控绑定（{ledger_root} · {loc_desc}）。"
        f"若本轮属于该项目开发/加功能/修 Bug/UI 改造/重构/上线任务，开工前必须先 read_file 读取 {SKILL_PATH} "
        f"与必要账本并执行总控流程；纯问答/非研发业务或用户说“直接改/退出总控”时直接放行。"
    )


def handle_pre_invocation(payload: dict, state_path: Path, state: dict) -> dict:
    user_input = cleaned(payload.get("lastUserInput", ""))
    turn = payload.get("turn_id") or payload.get("turnId") or payload.get("event_id")
    if turn is None and payload.get("hook_event_name"):
        turn = uuid.uuid4().hex
    key = str(turn) if turn is not None else user_input
    if not turn and payload.get("transcriptPath"):
        # Hosts with no turn id can still distinguish identical user events.
        log = Path(payload["transcriptPath"])
        if log.is_file() and not log.is_symlink() and log.stat().st_size <= MAX_TRANSCRIPT_BYTES:
            with log.open("rb") as stream:
                key += ":" + str(sum(b'"USER_INPUT"' in line for line in stream))
    input_hash = hashlib.blake2s(key.encode(), digest_size=8).hexdigest()
    cp_count, steps_since_cp, bytes_since_cp = inspect_transcript(payload)

    is_new_turn = input_hash != state.get("lastInjectedHash", "")
    compacted = cp_count > int(state.get("lastCompactionCount", 0))

    # 分支 A：退出总控（最高优先级）
    if user_input and EXIT_RE.search(user_input) and not re.search(r"(怎么|如何|是否|怎样).{0,8}(退出|关闭|停用)总控", user_input):
        state["active"] = False
        state["explicitDisabled"] = True
        state["reason"] = ""
        state["promptedInCurrentContext"] = False
        state["bypassedLastTurn"] = False
        state["turnsInCurrentContext"] = 0
        if is_new_turn:
            state["lastInjectedHash"] = input_hash
            state["lastCompactionCount"] = cp_count
            save_state(state_path, state)
            return inject_msg(
                "[dev-conductor 已退出] 用户已主动退出总控流程，本会话后续直接按常规方式处理，直到用户再次显式启用。"
            )
        save_state(state_path, state)
        return {}

    # 分支 B：显式开机
    if user_input and is_explicit_on(user_input) and not BYPASS_RE.search(user_input):
        was_active = bool(state.get("active"))
        was_prompted = bool(state.get("promptedInCurrentContext"))
        was_bypassed = bool(state.get("bypassedLastTurn"))
        state["active"] = True
        state["explicitDisabled"] = False
        state["reason"] = "explicit"
        state["bypassedLastTurn"] = False
        if is_new_turn or compacted:
            state["lastInjectedHash"] = input_hash
            state["lastCompactionCount"] = cp_count
            if (not was_active) or compacted:
                turns = 0
            else:
                turns = int(state.get("turnsInCurrentContext", 0)) + 1
            state["turnsInCurrentContext"] = turns

            if was_active and was_prompted and (not was_bypassed) and (not compacted) and (not SLASH_ON_RE.search(user_input)):
                save_state(state_path, state)
                return inject_msg(build_micro_anchor(turns, steps_since_cp, bytes_since_cp))

            state["promptedInCurrentContext"] = True
            save_state(state_path, state)
            _, ledger_files, ledger_label = find_dev_ledgers(payload)
            ledger_note = (
                f" 当前账本（{ledger_label}）：{', '.join(ledger_files)}。"
                if ledger_files
                else (f" 已绑定：{ledger_label}。" if ledger_label else "")
            )
            cp_note = "（已从上下文压缩恢复）" if compacted else ""
            warn = "" if compacted else build_budget_warning(turns, steps_since_cp, bytes_since_cp)
            return inject_msg(
                f"[dev-conductor 已激活 · 显式开机{cp_note}] 本轮必须严格执行 project-conductor 总控流程："
                f"先 read_file 读取 {SKILL_PATH}（若本轮尚未读取），按三档分流并亮出路线图，"
                f"遵守 单问澄清、选型与界面确认、gate.py 检查和 AC 对账。{ledger_note}{warn}"
            )
        save_state(state_path, state)
        return {}

    # 分支 C：单轮放行
    if user_input and BYPASS_RE.search(user_input):
        if is_new_turn:
            state["lastInjectedHash"] = input_hash
            state["lastCompactionCount"] = cp_count
            state["bypassedLastTurn"] = True
            state["skipTurn"] = payload.get("turn_id")
            state["promptedInCurrentContext"] = False
            save_state(state_path, state)
            return inject_msg("[dev-conductor 本轮放行] 用户要求直接修改，本轮跳过总控流程直接处理。")
        return {}

    # 分支 D：自动续接（workspace_ledger 或同会话已激活）
    if state.get("explicitDisabled"):
        return {}

    ledger_root, ledger_files, ledger_label = find_dev_ledgers(payload)
    should_active = bool(state.get("active")) or bool(ledger_root)
    if not should_active:
        return {}

    non_dev_re = load_non_dev_regex()
    if user_input and non_dev_re and non_dev_re.search(user_input):
        if not state.get("active"):
            return {}
        if is_new_turn:
            state["lastInjectedHash"] = input_hash
            state["lastCompactionCount"] = cp_count
            save_state(state_path, state)
        return {}

    state["active"] = True
    if not state.get("reason"):
        state["reason"] = "workspace_ledger"

    need_full = (
        (not bool(state.get("promptedInCurrentContext")))
        or bool(state.get("bypassedLastTurn"))
        or compacted
    )

    if need_full and (is_new_turn or compacted):
        state["lastInjectedHash"] = input_hash
        state["lastCompactionCount"] = cp_count
        state["promptedInCurrentContext"] = True
        state["bypassedLastTurn"] = False
        if compacted:
            state["turnsInCurrentContext"] = 0
        turns = int(state.get("turnsInCurrentContext", 0))
        save_state(state_path, state)
        cp_note = "（已从上下文压缩恢复）" if compacted else ""
        warn = "" if compacted else build_budget_warning(turns, steps_since_cp, bytes_since_cp)
        if ledger_root:
            loc_desc = f"{ledger_label}：{', '.join(ledger_files)}" if ledger_files else f"{ledger_label} 项目绑定标记"
            return inject_msg(
                f"[dev-conductor 自动续接激活{cp_note}] 工作区已存在总控绑定（{loc_desc}）。"
                f"若本轮属于开发/加功能/修 Bug/UI 改造/重构/上线，必须先 read_file 读取 {SKILL_PATH} "
                f"与相关账本，按总控路线执行并更新进度（纯概念问答/非研发业务可直接放行）。{warn}"
            )
        return inject_msg(
            f"[dev-conductor 同会话持续生效{cp_note}] 当前会话仍处于 project-conductor 总控模式，"
            f"请继续按总控流程推进（必要时重读 {SKILL_PATH}），遵守门禁与交付回执。{warn}"
        )

    if is_new_turn:
        turns = int(state.get("turnsInCurrentContext", 0)) + 1
        state["turnsInCurrentContext"] = turns
        state["lastInjectedHash"] = input_hash
        state["lastCompactionCount"] = cp_count
        save_state(state_path, state)
        return inject_msg(build_micro_anchor(turns, steps_since_cp, bytes_since_cp))

    return {}


def cleaned(text):
    text = re.sub(r"\x60{3}[\s\S]*?(?:\x60{3}|$)|(?m:^[ \t]*>.*$)", "", str(text))
    return re.sub(r'“[^”\n]*”|「[^」\n]*」|\x60[^\x60\n]*\x60|"[^"\n]*"', "", text).strip()


def guard(payload, state):
    if payload.get("tool_name") != "apply_patch" or state.get("explicitDisabled") or (
            state.get("bypassedLastTurn") and state.get("skipTurn") == payload.get("turn_id")):
        return {}
    cwd = Path(payload["cwd"]).resolve()
    patch = payload.get("tool_input", {}).get("command", "")
    for name in re.findall(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", patch, re.M):
        path = (cwd / name.strip()).resolve()
        for root in path.parents:
            base = gate.ledger(root)
            if not (base / "STATE.json").is_file():
                continue
            if path == base / "STATE.json":
                return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                    "permissionDecision": "deny", "permissionDecisionReason": "请通过 gate.py record 或 approve 核对修订号。"}}
            if path.is_relative_to(base) or path.name in ("README.md", "CHANGELOG.md", ".dev-conductor"):
                break
            try:
                errors = gate.inspect(base)
            except (ValueError, OSError, AttributeError, TypeError, KeyError):
                errors = ["项目记录无法核验"]
            if errors:
                return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": "Dev Conductor: 请先核对 gate.py check。" + "；".join(errors[:6])}}
            break
    return {}


def dispatch(payload):
    event = payload.get("hook_event_name") or payload.get("hookEventName")
    native = event in ("UserPromptSubmit", "BeforeAgent")
    if not native and event not in ("SessionStart", "PreInvocation", "PreToolUse"):
        return {}
    path = get_state_path(payload)
    state = load_state(path)
    if event == "PreToolUse":
        return guard(payload, state)
    if native:
        if payload.get("turn_id") is not None:
            token = hashlib.sha256(str(payload["turn_id"]).encode()).hexdigest()
            if token in state.get("seen", []):
                return {}
            state["seen"] = (state.get("seen", []) + [token])[-32:]
        payload["lastUserInput"] = payload.get("prompt", "")
        if payload.get("transcript_path"):
            payload["transcriptPath"] = payload["transcript_path"]
    try:
        if event == "SessionStart":
            result = handle_session_start(payload, path, state)
        else:
            result = handle_pre_invocation(payload, path, state)
    except AmbiguousProject:
        result = inject_msg("[dev-conductor] 匹配多个项目。研发操作前请确认唯一项目根，不要猜测或改动文件。")
    if not result or not native:
        return result
    text = result["injectSteps"][0]["systemMessage"]["systemMessage"]
    if state.get("active") and not state.get("bypassedLastTurn") and "匹配多个" not in text:
        try:
            root, _, _ = find_dev_ledgers(payload)
            if root:
                base = gate.ledger(Path(root))
                if (base / "STATE.json").is_file():
                    errors = gate.inspect(base)
                    if errors:
                        text += f" 正式开发前有 {len(errors)} 项待核验，先运行 gate.py check。"
                else:
                    text += " 旧账本须先核对最终交付形态、工具和界面，正式开发前补建 STATE.json。"
        except (ValueError, OSError, KeyError, TypeError, AttributeError):
            text += " 项目状态未核实，先复查账本。"
    output = {"additionalContext": text}
    if event != "BeforeAgent":
        output["hookEventName"] = event
    return {"hookSpecificOutput": output}


def main():
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        emit_json(dispatch(payload) if isinstance(payload, dict) else {})
    except Exception:
        emit_json({})


if __name__ == "__main__":
    main()
