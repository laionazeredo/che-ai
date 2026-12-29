import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List

from che_core.paths import get_che_home
from che_core.project_layout import get_workspaces_root
from che_core.registry import get_registry_path, registry_lookup_last

#: Prefix marking a hook that CRASHED, as opposed to one that deliberately allowed the call.
HOOK_FAILURE_MARKER = "CHE_HOOK_FAILED"


def hook_failure(exc: BaseException) -> Dict[str, Any]:
    """Render a crashed hook as a failure an operator can see, without blocking the tool call.

    A hook must never break the IDE, so the decision stays ``allow``. But ``allow`` carrying
    ``"Hook error: ..."`` is indistinguishable from a hook that ran and chose to allow — which is
    exactly how a broken hook goes unnoticed for weeks. The marker makes the crash greppable, the
    extra key makes it machine-detectable, and neither changes whether the tool call proceeds.
    """
    detail = f"{type(exc).__name__}: {exc}"
    return {
        "decision": "allow",
        "che_hook_failed": True,
        "reason": f"{HOOK_FAILURE_MARKER}: {detail}",
        "additionalContext": (
            f"{HOOK_FAILURE_MARKER}: this hook crashed and let the call through. {detail}. "
            "Re-run it by hand with the same stdin to see the full traceback."
        ),
    }


def _extract_paths(tool_args: Dict[str, Any]) -> List[str]:
    paths = []

    fp = tool_args.get("file_path")
    if fp and isinstance(fp, str):
        paths.append(fp)

    td = tool_args.get("target_directories")
    if isinstance(td, list):
        paths.extend([p for p in td if isinstance(p, str)])

    p = tool_args.get("path")
    if p and isinstance(p, str):
        paths.append(p)

    fps = tool_args.get("file_paths")
    if isinstance(fps, list):
        paths.extend([p for p in fps if isinstance(p, str)])

    cwd = tool_args.get("cwd")
    if cwd and isinstance(cwd, str):
        paths.append(cwd)

    ignores = tool_args.get("ignore")
    if isinstance(ignores, list):
        paths.extend([p for p in ignores if isinstance(p, str)])

    return paths


def _git_worktree_root(candidate: str) -> str:
    probe = Path(candidate).resolve()
    if probe.is_file():
        probe = probe.parent

    while not probe.is_dir():
        parent = probe.parent
        if parent == probe:
            return ""
        probe = parent

    try:
        res = subprocess.run(
            ["git", "-C", str(probe), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except Exception:
        pass
    return ""


def pretooluse_worktree_binding(input_json: Dict[str, Any]) -> Dict[str, Any]:
    session_id = input_json.get("sessionId") or input_json.get("session_id", "")
    tool_name = input_json.get("toolName") or input_json.get("tool_name", "")
    tool_args = input_json.get("toolArgs") or input_json.get("tool_input", {})

    guarded_tools = {
        "Read",
        "Glob",
        "Grep",
        "Edit",
        "Write",
        "RunCommand",
        "DeleteFile",
        "LS",
        "SearchCodebase",
        "Bash",
        "exec_command",
        "apply_patch",
    }
    if tool_name not in guarded_tools:
        return {"decision": "allow", "reason": "Tool not in guarded list"}

    workspaces_root = str(get_workspaces_root())
    candidate_paths = _extract_paths(tool_args)

    for p in candidate_paths:
        if str(p).startswith(workspaces_root):
            return {
                "decision": "allow",
                "reason": "§19 CHE_SESSIONS_ROOT EXCEPTION: target path is che generated/ephemeral data folder.",
            }

    bound_root = ""
    if session_id:
        entry = registry_lookup_last(session_id)
        if entry and entry.get("status") == "BOUND":
            bound_root = entry.get("worktree_root", "")

    if not bound_root:
        return {"decision": "allow", "reason": "§19: No BOUND entry for SESSION_ID in Level 1 registry.jsonl"}

    bound_normalised = _git_worktree_root(bound_root)
    if not bound_normalised:
        bound_normalised = str(Path(bound_root).resolve())

    violations = set()
    project_paths = 0
    session_paths = 0

    for p in candidate_paths:
        if p == workspaces_root or p.startswith(workspaces_root + "/"):
            session_paths += 1
            continue

        proj_root = _git_worktree_root(p)
        if not proj_root:
            continue

        project_paths += 1
        if proj_root != bound_normalised:
            violations.add(proj_root)

    if violations:
        uniq = ",".join(sorted(violations))
        registry_file = get_registry_path()
        reason = f"§19 WORKTREE SESSION BINDING VIOLATION (Level 1 Registry). sessionId={session_id} is BOUND in Level 1 registry ({registry_file}) to WORKTREE_ROOT={bound_normalised}. Tool={tool_name} attempted to access paths OUTSIDE bound worktree: {uniq}. Action: (1) cancel; (2) explicit AskUserQuestion re-bind."
        return {"decision": "block", "reason": reason}

    return {
        "decision": "allow",
        "reason": f"§19 OK Level 1 Registry: all detected project paths match BOUND_WORKTREE_ROOT={bound_normalised}",
    }


def posttooluse_lang_pt_check(input_json: Dict[str, Any]) -> Dict[str, Any]:
    session_id = input_json.get("sessionId") or input_json.get("session_id", "")
    tool_name = input_json.get("toolName") or input_json.get("tool_name", "")
    tool_args = input_json.get("toolArgs") or input_json.get("tool_input", {})

    if tool_name not in {"Edit", "Write", "apply_patch"}:
        return {"decision": "allow", "reason": "Hook3 lang-pt: tool not Edit/Write, skip."}

    file_path = tool_args.get("file_path", "")
    if not file_path:
        return {"decision": "allow", "reason": "Hook3 lang-pt: no file_path in toolArgs, skip."}

    lang_docs = "en"
    if session_id:
        entry = registry_lookup_last(session_id)
        if entry:
            flags = entry.get("flags", {})
            ld = flags.get("LANG_DOCS")
            if not ld:
                pt_check = flags.get("LANG_PT_CHECK", "ENABLED")
                ld = "pt-BR" if pt_check == "DISABLED" else "en"
            lang_docs = ld

    if lang_docs != "en":
        return {
            "decision": "allow",
            "reason": f"Hook3 lang-pt: SKIP per session LANG_DOCS={lang_docs} (≠en). sessionId={session_id}.",
        }

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        return {"decision": "allow", "reason": "Hook3 lang-pt: target file not readable post-write, skip."}

    pt_stopwords = [
        "não",
        "sim",
        "que",
        "de",
        "do",
        "da",
        "dos",
        "das",
        "para",
        "com",
        "sem",
        "por",
        "per",
        "este",
        "esta",
        "estes",
        "estas",
        "esse",
        "essa",
        "esses",
        "essas",
        "nós",
        "você",
        "vocês",
        "tem",
        "têm",
        "são",
        "foi",
        "fui",
        "ser",
        "estar",
        "estou",
        "é",
        "e",
        "ou",
        "mas",
        "porém",
        "todavia",
        "contudo",
        "portanto",
        "logo",
        "já",
        "até",
        "mais",
        "menos",
        "muito",
        "pouco",
        "hoje",
        "ontem",
        "amanhã",
        "trabalho",
        "trabalhar",
        "projeto",
        "ticket",
        "tarefa",
        "sessão",
        "usuário",
        "arquivo",
        "código",
        "erro",
        "sucesso",
        "falha",
        "mudança",
        "alteração",
        "implementação",
        "verificação",
        "validação",
        "execução",
        "criar",
        "criado",
        "remover",
        "removido",
        "adicionar",
        "adicionado",
        "atualizar",
        "atualizado",
        "corrigir",
        "corrigido",
        "testar",
        "testado",
        "aprovar",
        "aprovado",
        "rejeitar",
        "rejeitado",
        "problema",
        "solução",
        "resultado",
        "esperado",
        "obtido",
        "função",
        "método",
        "classe",
        "variável",
        "parâmetro",
        "retorno",
        "entrada",
        "saída",
    ]

    words = re.findall(r"\b\w+\b", content.lower())
    pt_hits = sum(1 for w in words if w in pt_stopwords)

    lines = content.split("\n")
    diacritic_lines = sum(1 for line in lines if re.search(r"[çãõÇÃÕáàâéêíóôúÁÀÂÉÊÍÓÔÚ]", line))

    if pt_hits >= 4 or (diacritic_lines >= 2 and pt_hits >= 2):
        sample_lines = []
        for i, line in enumerate(lines):
            if re.search(r"[çãõÇÃÕáàâéêíóôúÁÀÂÉÊÍÓÔÚ]", line) or any(w in line.lower() for w in pt_stopwords):
                sample_lines.append(f"  L{i + 1}: {line.strip()}")
                if len(sample_lines) >= 3:
                    break

        reason = f"PT-BR text detected in written file (stopword_hits={pt_hits}, diacritic_lines={diacritic_lines}). Signal only — NO auto-correction performed."
        addl = f"""ACTION REQUIRED by AGENT: AskUserQuestion to user BEFORE PROCEEDING further: Portuguese text detected in file {file_path}.
Current project LANG_DOCS=en (default). What do you want to do?
(A) Translate detected content to English (recommended to maintain LANG_DOCS=en)
(B) Keep in Portuguese — IN THIS SPECIFIC FILE (justify, and if it is a new pattern apply in (C))
(C) CONFIGURE THIS PROJECT/SESSION with LANG_DOCS=pt-BR. Add via `che registry_append "$SESSION_ID" FLAGS "$WORKTREE_ROOT" '{{"flags":{{"LANG_DOCS":"pt-BR"}}}}'` to Level 1 registry.jsonl.
Sample lines: {"; ".join(sample_lines)}
File analyzed: {file_path}"""
        return {"decision": "warn", "reason": reason, "additionalContext": addl}

    return {
        "decision": "allow",
        "reason": f"Hook3 lang-pt: OK no PT-BR content detected in {file_path} (stopword_hits={pt_hits} diacritic_lines={diacritic_lines})",
    }


def posttooluse_3layer_dedup(input_json: Dict[str, Any]) -> Dict[str, Any]:
    tool_name = input_json.get("toolName") or input_json.get("tool_name", "")
    tool_args = input_json.get("toolArgs") or input_json.get("tool_input", {})

    if tool_name not in {"Edit", "Write", "apply_patch"}:
        return {"decision": "allow"}

    file_path = tool_args.get("file_path", "")
    if not file_path:
        return {"decision": "allow"}

    che_home = get_che_home()
    skills_dir = che_home / "skills"

    filename = Path(file_path).name
    dirname = Path(file_path).parent

    is_layer1 = dirname.name == "user_rules" and filename.endswith(".md")
    is_layer2 = filename in {"CHE_RULES.md", "CHE_COMMANDS.md"} and dirname == che_home

    if not (is_layer1 or is_layer2):
        return {"decision": "allow"}

    new_content = ""
    if Path(file_path).is_file():
        with open(file_path, "r", encoding="utf-8") as f:
            new_content = f.read()
    else:
        new_content = tool_args.get("content", "")

    if not new_content:
        return {"decision": "allow"}

    filtered_lines = []
    for line in new_content.split("\n"):
        line = line.strip()
        if not line:
            continue
        if re.match(r"^#{1,6}\s", line):
            continue
        if re.match(r"^[-|]{3,}$", line):
            continue
        if "file:///" in line:
            continue
        if re.match(r"^\|\s*---", line):
            continue
        filtered_lines.append(line)

    if not filtered_lines:
        return {"decision": "allow"}

    # Check duplicates against each SKILL.md's line set — one read per skill, exact-line match.
    dup_hits = []
    for skill_file in skills_dir.rglob("SKILL.md"):
        try:
            with open(skill_file, "r", encoding="utf-8") as f:
                skill_lines = {ln.strip() for ln in f}
        except Exception:
            continue
        dup_hits.extend(f"{skill_file}: {line}" for line in filtered_lines if line in skill_lines)

    if len(dup_hits) < 4:
        return {"decision": "allow"}

    top_hits = dup_hits[:6]
    layer = f"Layer 1 (user_rules/{filename})" if is_layer1 else f"Layer 2 ({filename})"

    layer_desc = f"{layer} contains content that already exists in Layer 3 skills/*/SKILL.md."
    action_needed = f"3-Layer Architecture HARD STOP: Layer 3 OWNS the rule body. Move the duplicate body to the skill; leave ONLY title + link to SKILL.md in {layer}. Duplicates of ≥4 lines detected: {len(dup_hits)} identical lines already present in skills/"
    warning_msg = f"{layer_desc} | {action_needed} | Top hits: {top_hits}"

    return {"decision": "allow", "additionalContext": warning_msg}


def posttooluse_git_worktree(input_json: Dict[str, Any]) -> Dict[str, Any]:
    """Hook POINT-3: detects `git worktree add/remove/prune` via RunCommand and auto-manages L3 .wt/__branch/

    NOT a `git worktree` wrapper — we DO NOT create a new command.
    We only detect when the user uses the canonical tool (git) and enrich Che.
    """
    tool_name = input_json.get("toolName") or input_json.get("tool_name", "")
    tool_args = input_json.get("toolArgs") or input_json.get("tool_input", {})

    if tool_name not in {"RunCommand", "Bash", "exec_command"}:
        return {"decision": "allow", "reason": "Worktree hook: not a shell command."}

    command = ""
    for key in ("command", "cmd", "script"):
        if isinstance(tool_args.get(key), str):
            command = tool_args[key]
            break

    if not command:
        return {"decision": "allow", "reason": "Worktree hook: no shell command text."}

    cmd_clean = re.sub(r"\s+", " ", command.strip())

    worktree_add_match = re.search(r"git(?:\.exe)?\s+worktree\s+add\s+(?:-[^\s]+\s+)*([^\s|;|&]+)", cmd_clean)
    worktree_remove_match = re.search(r"git(?:\.exe)?\s+worktree\s+(?:remove|prune)\b", cmd_clean)

    if not worktree_add_match and not worktree_remove_match:
        return {"decision": "allow", "reason": "Worktree hook: no `git worktree add/remove/prune` detected."}

    from che_core.workspaces import cleanup_worktree_l3, ensure_worktree_l3_dirs

    notes: List[str] = []
    acted = False

    if worktree_add_match:
        worktree_path = worktree_add_match.group(1).strip().strip('"').strip("'")
        if worktree_path:
            try:
                resolved = Path(worktree_path).expanduser()
                if not resolved.is_absolute():
                    cwd = tool_args.get("cwd") or str(Path.cwd())
                    resolved = (Path(cwd) / resolved).resolve()
                res = ensure_worktree_l3_dirs(str(resolved), session_id="git-worktree-add-hook")
                acted = True
                notes.append(
                    f"AUTO: created L3 .wt/__branch/ for new worktree detected at {resolved}. "
                    f"CHE_WORKSPACE_SHARED={res.get('CHE_WORKSPACE_SHARED')}."
                )
            except Exception as e:
                notes.append(f"WARN: L3 bootstrap failed for {worktree_path}: {e}")

    if worktree_remove_match:
        cwd = tool_args.get("cwd") or str(Path.cwd())
        try:
            res = cleanup_worktree_l3(str(cwd))
            acted = True
            notes.append(
                f"AUTO: L3 moved to trash after git worktree remove/prune detected. Result={json.dumps(res, default=str)}."
            )
        except Exception as e:
            notes.append(f"WARN: L3 cleanup failed at cwd={cwd}: {e}")

    ctx = " | ".join(notes) if notes else ""
    out: Dict[str, Any] = {"decision": "allow", "reason": f"Worktree hook: acted={acted}."}
    if ctx:
        out["additionalContext"] = f"[git worktree hook] {ctx}"
    return out
