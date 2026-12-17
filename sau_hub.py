import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
from flask import Blueprint, jsonify, request, send_file
from werkzeug.utils import secure_filename
from conf import BASE_DIR
from sau_commands.arguments import resolve_account_file

hub_bp = Blueprint("hub", __name__, url_prefix="/hub")

PLATFORMS = {
    "bilibili": {"label": "B站 (Bilibili)", "has_tid": True, "headed_login": False, "interactive_console": True},
    "youtube": {"label": "YouTube", "has_visibility": True, "headed_login": True},
    "douyin": {"label": "抖音 (Douyin)", "headed_login": True},
    "xiaohongshu": {"label": "小红书 (Xiaohongshu)", "headed_login": True},
}

ACCOUNTS_FILE = Path(BASE_DIR) / "db" / "hub_accounts.json"
PROJECTS_FILE = Path(BASE_DIR) / "db" / "hub_projects.json"
JOBS_FILE = Path(BASE_DIR) / "db" / "hub_jobs.json"

DEFAULT_PROJECTS = [
    {
        "id": "default",
        "name": "默认项目模板",
        "target_url": "",
        "utm_campaign": "launch",
        "video_dirs": [],
        "defaults": {
            "bilibili": {"enabled": True, "account": "main", "title": "", "desc": "", "tags": "", "tid": 17},
            "youtube": {"enabled": True, "account": "main", "title": "", "desc": "", "tags": "", "visibility": "public"},
            "douyin": {"enabled": True, "account": "main", "title": "", "desc": "", "tags": ""},
            "xiaohongshu": {"enabled": True, "account": "main", "title": "", "desc": "", "tags": ""},
        },
    }
]

_jobs_lock = threading.Lock()
_jobs = {}
_job_order = []
_job_procs = {}


def _load_jobs_from_disk() -> None:
    if not JOBS_FILE.exists():
        return
    try:
        items = json.loads(JOBS_FILE.read_text(encoding="utf-8"))
        if isinstance(items, list):
            for j in items[:40]:
                jid = j.get("id")
                if not jid:
                    continue
                if j.get("status") == "running":
                    j["status"] = "failed"
                _jobs[jid] = j
                _job_order.append(jid)
    except Exception:
        pass


def _save_jobs_to_disk() -> None:
    try:
        JOBS_FILE.parent.mkdir(parents=True, exist_ok=True)
        items = [_jobs[jid] for jid in _job_order if jid in _jobs][:40]
        JOBS_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


_load_jobs_from_disk()


def _sau_exe() -> str:
    candidate = Path(sys.executable).parent / ("sau.exe" if os.name == "nt" else "sau")
    if candidate.exists():
        return str(candidate)
    return str(Path(BASE_DIR) / ".venv" / "Scripts" / "sau.exe")


def _load_accounts() -> dict:
    default = {p: ["main"] for p in PLATFORMS}
    if not ACCOUNTS_FILE.exists():
        return default
    try:
        data = json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))
        for p in PLATFORMS:
            if not isinstance(data.get(p), list) or not data[p]:
                data[p] = ["main"]
        return data
    except Exception:
        return default


def _save_accounts(data: dict) -> None:
    ACCOUNTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    ACCOUNTS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_projects() -> list:
    if not PROJECTS_FILE.exists():
        _save_projects(DEFAULT_PROJECTS)
        return DEFAULT_PROJECTS
    try:
        data = json.loads(PROJECTS_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list) and data:
            return data
    except Exception:
        pass
    return DEFAULT_PROJECTS


def _save_projects(projects: list) -> None:
    PROJECTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    PROJECTS_FILE.write_text(json.dumps(projects, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_yt_proxy() -> str:
    conf_path = Path(BASE_DIR) / "conf.py"
    if not conf_path.exists():
        return ""
    text = conf_path.read_text(encoding="utf-8")
    m = re.search(r'^YT_PROXY\s*=\s*(.+)$', text, re.M)
    if not m:
        return ""
    raw = m.group(1).strip()
    if raw in ("None", '""', "''"):
        return ""
    return raw.strip('"\'')


def _write_yt_proxy(proxy: str) -> None:
    conf_path = Path(BASE_DIR) / "conf.py"
    text = conf_path.read_text(encoding="utf-8") if conf_path.exists() else ""
    value = f'"{proxy}"' if proxy else "None"
    if re.search(r'^YT_PROXY\s*=', text, re.M):
        text = re.sub(r'^YT_PROXY\s*=.*$', f'YT_PROXY = {value}', text, flags=re.M)
    else:
        text += f"\nYT_PROXY = {value}\n"
    conf_path.write_text(text, encoding="utf-8")


def _scan_media(extra_dirs: list | None = None, include_images: bool = False) -> list:
    video_exts = {".mp4", ".mov", ".mkv", ".webm", ".flv"}
    image_exts = {".jpg", ".jpeg", ".png", ".webp"}
    allowed = video_exts | image_exts if include_images else video_exts
    dirs = [Path(BASE_DIR) / "videoFile", Path(BASE_DIR) / "videos"]
    for raw in extra_dirs or []:
        raw = str(raw or "").strip()
        if raw:
            dirs.append(Path(raw))
    found = []
    seen = set()
    video_file_dir = (Path(BASE_DIR) / "videoFile").resolve()
    for folder in dirs:
        if not folder.is_dir():
            continue
        for p in sorted(folder.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            ext = p.suffix.lower()
            if p.is_file() and ext in allowed:
                resolved = p.resolve()
                key = str(resolved)
                if key in seen:
                    continue
                seen.add(key)
                st = p.stat()
                found.append({
                    "name": p.name,
                    "path": key,
                    "dir": folder.name,
                    "kind": "image" if ext in image_exts else "video",
                    "size_mb": round(st.st_size / (1024 * 1024), 2),
                    "updated_at": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime)),
                    "deletable": resolved.parent == video_file_dir,
                })
    return found


def _scan_videos(extra_dirs: list | None = None) -> list:
    return _scan_media(extra_dirs, include_images=False)


def _append_utm_url(base_url: str, platform: str, campaign: str) -> str:
    parsed = urlparse(base_url.strip())
    q = dict(parse_qsl(parsed.query))
    q["utm_source"] = platform
    q["utm_medium"] = "video"
    if campaign:
        q["utm_campaign"] = campaign
    return urlunparse(parsed._replace(query=urlencode(q)))


def _create_job(kind: str, summary: str, steps: list) -> dict:
    job_id = uuid.uuid4().hex[:10]
    job = {
        "id": job_id,
        "kind": kind,
        "summary": summary,
        "status": "running",
        "created_at": time.strftime("%H:%M:%S"),
        "steps": steps,
        "logs": [],
    }
    with _jobs_lock:
        _jobs[job_id] = job
        _job_order.insert(0, job_id)
        if len(_job_order) > 40:
            old = _job_order.pop()
            _jobs.pop(old, None)
        _save_jobs_to_disk()
    return job


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _append_log(job_id: str, line: str) -> None:
    clean = _ANSI_RE.sub("", line).rstrip("\r\n")
    with _jobs_lock:
        job = _jobs.get(job_id)
        if job is not None:
            job["logs"].append(clean)
            if len(job["logs"]) > 600:
                job["logs"] = job["logs"][-600:]


def _run_cmd(job_id: str, cmd: list, step_index: int = 0) -> int:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(Path(BASE_DIR) / ".runtime" / "ms-playwright")
    with _jobs_lock:
        job = _jobs.get(job_id)
        if job and step_index < len(job["steps"]):
            job["steps"][step_index]["status"] = "running"
    _append_log(job_id, f"$ {' '.join(cmd)}")
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(BASE_DIR),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        with _jobs_lock:
            _job_procs[job_id] = proc
        assert proc.stdout is not None
        for line in proc.stdout:
            _append_log(job_id, line)
        rc = proc.wait()
    except Exception as exc:
        _append_log(job_id, f"[ERROR] {exc}")
        rc = 1
    finally:
        with _jobs_lock:
            _job_procs.pop(job_id, None)
    with _jobs_lock:
        job = _jobs.get(job_id)
        if job and step_index < len(job["steps"]):
            job["steps"][step_index]["status"] = "success" if rc == 0 else "failed"
        _save_jobs_to_disk()
    return rc


def _account_details() -> list:
    accounts = _load_accounts()
    rows = []
    for platform, meta in PLATFORMS.items():
        for acc in accounts.get(platform, ["main"]):
            cookie_path = resolve_account_file(platform, acc)
            exists = cookie_path.is_file() and cookie_path.stat().st_size > 2
            updated_at = time.strftime("%Y-%m-%d %H:%M", time.localtime(cookie_path.stat().st_mtime)) if exists else ""
            rows.append({
                "platform": platform,
                "platform_label": meta["label"],
                "account": acc,
                "logged_in": exists,
                "cookie_file": str(cookie_path),
                "updated_at": updated_at,
            })
    return rows


@hub_bp.route("/status", methods=["GET"])
def hub_status():
    projects = _load_projects()
    project_id = (request.args.get("project_id") or "").strip()
    extra_dirs = []
    if project_id:
        for proj in projects:
            if proj.get("id") == project_id:
                extra_dirs.extend(proj.get("video_dirs") or [])
    else:
        for proj in projects:
            extra_dirs.extend(proj.get("video_dirs") or [])
    return jsonify({
        "code": 200,
        "data": {
            "platforms": PLATFORMS,
            "accounts": _load_accounts(),
            "account_details": _account_details(),
            "projects": projects,
            "videos": _scan_videos(extra_dirs),
            "yt_proxy": _read_yt_proxy(),
        },
    })


@hub_bp.route("/projects", methods=["POST"])
def hub_save_project():
    body = request.get_json(silent=True) or {}
    name = str(body.get("name") or "").strip()
    if not name:
        return jsonify({"code": 400, "msg": "项目名称不能为空"}), 400
    proj_id = str(body.get("id") or "").strip() or uuid.uuid4().hex[:8]
    video_dirs = [str(d).strip() for d in (body.get("video_dirs") or []) if str(d).strip()]
    item = {
        "id": proj_id,
        "name": name,
        "target_url": str(body.get("target_url") or "").strip(),
        "utm_campaign": str(body.get("utm_campaign") or "").strip(),
        "video_dirs": video_dirs,
        "defaults": body.get("defaults") or {},
    }
    projects = _load_projects()
    updated = False
    for idx, p in enumerate(projects):
        if p.get("id") == proj_id:
            projects[idx] = item
            updated = True
            break
    if not updated:
        projects.append(item)
    _save_projects(projects)
    return jsonify({"code": 200, "msg": "项目模板已保存", "data": {"project": item, "projects": projects}})


@hub_bp.route("/projects/<proj_id>", methods=["DELETE"])
def hub_delete_project(proj_id: str):
    projects = [p for p in _load_projects() if p.get("id") != proj_id]
    if not projects:
        return jsonify({"code": 400, "msg": "至少保留一个项目模板"}), 400
    _save_projects(projects)
    return jsonify({"code": 200, "msg": "项目模板已删除", "data": {"projects": projects}})


@hub_bp.route("/config", methods=["POST"])
def hub_config():
    body = request.get_json(silent=True) or {}
    if "yt_proxy" in body:
        _write_yt_proxy(str(body.get("yt_proxy") or "").strip())
    return jsonify({"code": 200, "msg": "配置已保存", "data": {"yt_proxy": _read_yt_proxy()}})


@hub_bp.route("/account", methods=["POST"])
def hub_add_account():
    body = request.get_json(silent=True) or {}
    platform = str(body.get("platform") or "").strip()
    account = str(body.get("account") or "").strip()
    if platform not in PLATFORMS or not account:
        return jsonify({"code": 400, "msg": "无效平台或账号名"}), 400
    data = _load_accounts()
    if account not in data[platform]:
        data[platform].append(account)
        _save_accounts(data)
    return jsonify({"code": 200, "msg": f"已添加账号 {account}", "data": data})


@hub_bp.route("/account", methods=["DELETE"])
def hub_delete_account():
    body = request.get_json(silent=True) or {}
    platform = str(body.get("platform") or "").strip()
    account = str(body.get("account") or "").strip()
    if platform not in PLATFORMS or not account:
        return jsonify({"code": 400, "msg": "无效平台或账号名"}), 400
    data = _load_accounts()
    remaining = [a for a in data[platform] if a != account]
    if not remaining:
        return jsonify({"code": 400, "msg": "每个平台至少保留一个账号标识"}), 400
    data[platform] = remaining
    _save_accounts(data)
    return jsonify({"code": 200, "msg": f"已移除账号 {account}", "data": data})


@hub_bp.route("/upload-local", methods=["POST"])
def hub_upload_local():
    if "file" not in request.files:
        return jsonify({"code": 400, "msg": "未选择文件"}), 400
    f = request.files["file"]
    if not f.filename:
        return jsonify({"code": 400, "msg": "文件名为空"}), 400
    ext = Path(f.filename).suffix or ".mp4"
    safe = secure_filename(Path(f.filename).stem) or "video"
    target_dir = Path(BASE_DIR) / "videoFile"
    target_dir.mkdir(parents=True, exist_ok=True)
    out = target_dir / f"{uuid.uuid4().hex[:8]}_{safe}{ext}"
    f.save(out)
    return jsonify({
        "code": 200,
        "msg": "上传成功",
        "data": {
            "name": out.name,
            "path": str(out.resolve()),
            "size_mb": round(out.stat().st_size / (1024 * 1024), 2),
        },
    })


@hub_bp.route("/login", methods=["POST"])
def hub_login():
    body = request.get_json(silent=True) or {}
    platform = str(body.get("platform") or "").strip()
    account = str(body.get("account") or "main").strip()
    if platform not in PLATFORMS:
        return jsonify({"code": 400, "msg": "不支持的平台"}), 400
    accounts = _load_accounts()
    if account not in accounts[platform]:
        accounts[platform].append(account)
        _save_accounts(accounts)
    cmd = [_sau_exe(), platform, "login", "--account", account]
    if PLATFORMS[platform].get("headed_login"):
        cmd.append("--headed")
    if PLATFORMS[platform].get("interactive_console") and os.name == "nt":
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["PLAYWRIGHT_BROWSERS_PATH"] = str(Path(BASE_DIR) / ".runtime" / "ms-playwright")
        shell_line = f'"{_sau_exe()}" {platform} login --account "{account}"'
        subprocess.Popen(
            ["cmd", "/k", _sau_exe(), platform, "login", "--account", account],
            cwd=str(BASE_DIR),
            env=env,
            creationflags=subprocess.CREATE_NEW_CONSOLE,
        )
        job = _create_job(
            "login",
            f"{PLATFORMS[platform]['label']} 登录 ({account})",
            [{"platform": platform, "account": account, "status": "success"}],
        )
        with _jobs_lock:
            _jobs[job["id"]]["status"] = "success"
            _jobs[job["id"]]["logs"] = [
                f"已在桌面弹出独立终端窗口运行: {shell_line}",
                "请在弹出的黑色终端窗口中扫码登录（如果二维码显示不全，可打开 E:\\code\\social-auto-upload\\qrcode.png 扫码）。",
                "扫码成功后关闭该终端，再点击「检测登录态」确认生效即可。",
            ]
        return jsonify({"code": 200, "msg": "已弹出 B站 扫码登录终端窗口，请查看任务栏/桌面", "data": job})

    job = _create_job(
        "login",
        f"{PLATFORMS[platform]['label']} 登录 ({account})",
        [{"platform": platform, "account": account, "status": "pending"}],
    )

    def worker():
        rc = _run_cmd(job["id"], cmd, 0)
        with _jobs_lock:
            _jobs[job["id"]]["status"] = "success" if rc == 0 else "failed"

    threading.Thread(target=worker, daemon=True).start()
    return jsonify({"code": 200, "msg": "已弹出浏览器登录窗口，请在窗口中完成扫码/登录", "data": job})


@hub_bp.route("/check", methods=["POST"])
def hub_check():
    body = request.get_json(silent=True) or {}
    platform = str(body.get("platform") or "").strip()
    account = str(body.get("account") or "main").strip()
    if platform not in PLATFORMS:
        return jsonify({"code": 400, "msg": "不支持的平台"}), 400
    cmd = [_sau_exe(), platform, "check", "--account", account]
    job = _create_job(
        "check",
        f"{PLATFORMS[platform]['label']} 检测登录态 ({account})",
        [{"platform": platform, "account": account, "status": "pending"}],
    )

    def worker():
        rc = _run_cmd(job["id"], cmd, 0)
        with _jobs_lock:
            _jobs[job["id"]]["status"] = "success" if rc == 0 else "failed"

    threading.Thread(target=worker, daemon=True).start()
    return jsonify({"code": 200, "msg": "正在检测登录态", "data": job})


@hub_bp.route("/publish", methods=["POST"])
def hub_publish():
    body = request.get_json(silent=True) or {}
    file_path = str(body.get("file") or "").strip()
    thumbnail = str(body.get("thumbnail") or "").strip()
    target_url = str(body.get("target_url") or "").strip()
    utm_campaign = str(body.get("utm_campaign") or "").strip()
    append_utm = bool(body.get("append_utm", False))
    targets = body.get("targets") or []
    if not file_path or not Path(file_path).is_file():
        return jsonify({"code": 400, "msg": f"视频文件不存在：{file_path}"}), 400
    if not targets:
        return jsonify({"code": 400, "msg": "请至少勾选一个发布平台"}), 400

    steps = []
    commands = []
    for t in targets:
        platform = str(t.get("platform") or "").strip()
        account = str(t.get("account") or "main").strip()
        title = str(t.get("title") or "").strip()
        desc = str(t.get("desc") or "").strip()
        tags = str(t.get("tags") or "").strip()
        schedule = str(t.get("schedule") or "").strip()
        if platform not in PLATFORMS:
            return jsonify({"code": 400, "msg": f"不支持的平台：{platform}"}), 400
        if not title:
            return jsonify({"code": 400, "msg": f"{PLATFORMS[platform]['label']} 标题不能为空"}), 400

        if append_utm and target_url and target_url not in desc:
            utm_link = _append_utm_url(target_url, platform, utm_campaign)
            desc = f"{desc}\n\n{utm_link}" if desc else utm_link

        cmd = [_sau_exe(), platform, "upload-video", "--account", account, "--file", file_path, "--title", title]
        if platform == "bilibili":
            tid = str(t.get("tid") or "17").strip()
            cmd += ["--desc", desc or title, "--tid", tid]
        else:
            if desc:
                cmd += ["--desc", desc]
        if tags:
            cmd += ["--tags", tags]
        if thumbnail and Path(thumbnail).is_file():
            cmd += ["--thumbnail", thumbnail]
        if platform == "youtube":
            vis = str(t.get("visibility") or "public").strip()
            if vis in ("public", "unlisted", "private"):
                cmd += ["--visibility", vis]
        if platform in ("youtube", "douyin", "xiaohongshu") and t.get("headed"):
            cmd.append("--headed")
        if schedule:
            cmd += ["--schedule", schedule]

        steps.append({"platform": platform, "account": account, "status": "pending"})
        commands.append(cmd)

    names = " + ".join(f"{PLATFORMS[s['platform']]['label']}({s['account']})" for s in steps)
    job = _create_job("publish", f"一键发布：{names}", steps)

    def worker():
        ok_all = True
        for idx, cmd in enumerate(commands):
            rc = _run_cmd(job["id"], cmd, idx)
            if rc != 0:
                ok_all = False
        with _jobs_lock:
            _jobs[job["id"]]["status"] = "success" if ok_all else "failed"

    threading.Thread(target=worker, daemon=True).start()
    return jsonify({"code": 200, "msg": "已开始多平台发布任务", "data": job})


@hub_bp.route("/jobs", methods=["GET"])
def hub_jobs():
    with _jobs_lock:
        items = [_jobs[jid] for jid in _job_order if jid in _jobs]
    return jsonify({"code": 200, "data": items})


@hub_bp.route("/jobs/<job_id>", methods=["GET"])
def hub_job_detail(job_id: str):
    with _jobs_lock:
        job = _jobs.get(job_id)
    if not job:
        return jsonify({"code": 404, "msg": "任务不存在"}), 404
    return jsonify({"code": 200, "data": job})


@hub_bp.route("/jobs/<job_id>/stop", methods=["POST"])
def hub_job_stop(job_id: str):
    with _jobs_lock:
        proc = _job_procs.get(job_id)
        job = _jobs.get(job_id)
    if not job:
        return jsonify({"code": 404, "msg": "任务不存在"}), 404
    if proc is not None and proc.poll() is None:
        try:
            proc.terminate()
        except Exception:
            pass
    with _jobs_lock:
        job["status"] = "failed"
        for s in job.get("steps", []):
            if s.get("status") in ("running", "pending"):
                s["status"] = "failed"
    _append_log(job_id, "[已手动停止任务]")
    with _jobs_lock:
        _save_jobs_to_disk()
    return jsonify({"code": 200, "msg": "已停止任务", "data": job})


@hub_bp.route("/media", methods=["GET"])
def hub_media():
    extra_dirs = []
    for proj in _load_projects():
        extra_dirs.extend(proj.get("video_dirs") or [])
    items = _scan_media(extra_dirs, include_images=True)
    return jsonify({"code": 200, "data": items})


@hub_bp.route("/media/delete", methods=["POST"])
def hub_media_delete():
    body = request.get_json(silent=True) or {}
    raw_path = str(body.get("path") or "").strip()
    if not raw_path:
        return jsonify({"code": 400, "msg": "缺少文件路径"}), 400
    target = Path(raw_path).resolve()
    allowed_dir = (Path(BASE_DIR) / "videoFile").resolve()
    if target.parent != allowed_dir or not target.is_file():
        return jsonify({"code": 403, "msg": "仅允许删除上传到 videoFile 目录的素材，项目原片受保护"}), 403
    target.unlink()
    return jsonify({"code": 200, "msg": f"已删除 {target.name}"})


@hub_bp.route("/file", methods=["GET"])
def hub_serve_file():
    raw_path = str(request.args.get("path") or "").strip()
    if not raw_path:
        return jsonify({"code": 400, "msg": "缺少文件路径"}), 400
    target = Path(raw_path).resolve()
    extra_dirs = []
    for proj in _load_projects():
        extra_dirs.extend(proj.get("video_dirs") or [])
    allowed_paths = {item["path"] for item in _scan_media(extra_dirs, include_images=True)}
    if str(target) not in allowed_paths or not target.is_file():
        return jsonify({"code": 404, "msg": "文件不存在或无权访问"}), 404
    return send_file(target)
