"""Rebuild an offline review snapshot using Git and existing, local evidence only."""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8").strip()


def build(evidence_root: Path) -> dict:
    base, head = "55cbc32", "9848138"
    files = git("diff", "--name-only", base, head).splitlines()
    changes = []
    for name in files:
        changes.append(
            {
                "id": name,
                "title": name,
                "status": "变更",
                "summary": "pytest 导入路径" if name == "pyproject.toml" else "仅注释与空行格式",
                "source": f"git diff {base} {head} -- {name}",
                "evidence": git("diff", base, head, "--", name),
            }
        )

    def read(name: str) -> str:
        path = evidence_root / name
        return path.read_text(encoding="utf-8-sig", errors="replace") if path.exists() else ""

    def result(name: str):
        match = re.search(r"exit_code=(\d+) elapsed_seconds=([\d.]+)", read(name))
        return (int(match[1]), float(match[2])) if match else (None, None)

    def outcome(value):
        return "未知" if value[0] is None else "通过" if value[0] == 0 else "失败"

    backend, frontend = result("backend-build-result.txt"), result("frontend-build-result.txt")
    runtime_text = read("runtime-verification.json")
    runtime = json.loads(runtime_text) if runtime_text else None
    log = read("backend-build.log")
    stages = []
    for label, step in [("系统依赖安装", 7), ("Python 依赖安装", 10), ("镜像导出（四服务并行，取一项）", 15)]:
        match = re.search(rf"^#{step} DONE ([\d.]+)s", log, re.M)
        stages.append(
            {
                "title": label,
                "seconds": float(match[1]) if match else None,
                "source": f"backend-build.log / #{step} DONE",
            }
        )
    checks = [
        {
            "id": "backend-build",
            "title": "后端完整构建",
            "status": outcome(backend),
            "summary": f"无缓存 · {backend[1]} 秒" if backend[1] else "构建日志缺失",
            "source": str(evidence_root / "backend-build-result.txt"),
            "evidence": read("backend-build-result.txt") or "未找到原始记录",
            "child": "build",
        },
        {
            "id": "frontend-build",
            "title": "前端生产构建",
            "status": outcome(frontend),
            "summary": f"tsc + Vite · {frontend[1]} 秒" if frontend[1] else "构建日志缺失",
            "source": str(evidence_root / "frontend-build.log"),
            "evidence": read("frontend-build.log") or "未找到原始记录",
        },
        {
            "id": "runtime",
            "title": "部署源码一致性",
            "status": "未知"
            if not runtime
            else "通过"
            if all(not s["mismatches"] for s in runtime["services"])
            else "失败",
            "summary": "四服务 × 48 个文件" if runtime else "部署核验记录缺失",
            "source": str(evidence_root / "runtime-verification.json"),
            "evidence": runtime_text or "未找到原始记录",
        },
    ]
    for ident, title, summary, evidence in [
        (
            "pytest",
            "后端回归",
            "160 / 160 · 111.52 秒",
            "本会话上一轮实测：160 passed, 1 warning in 111.52s。独立 PostgreSQL 与专用临时目录。1 条 Starlette / AnyIO 弃用警告。该轮结果仅有会话工具回执，未保存原始日志；不能冒充可重新读取的日志证据。",
        ),
        (
            "vitest",
            "前端回归",
            "14 / 14 · 5 个文件",
            "本会话上一轮 npm test：5 files / 14 tests passed。仅有会话工具回执，未保存该轮日志。",
        ),
        (
            "lint",
            "Lint 与类型检查",
            "Ruff / mypy / ESLint / tsc",
            "本会话上一轮四项实测通过；mypy 检查 30 个源文件。仅有会话工具回执，未保存该轮日志。",
        ),
        (
            "smoke",
            "运行冒烟",
            "入口、代理、鉴权与 CSRF",
            "本会话上一轮：5174 页面 200；/api/health ok；CSRF 签发成功；错误凭据 401；缺 CSRF 登录 403；未登录视频列表 401。仅有会话工具回执；未执行真实视频与模型闭环。",
        ),
        (
            "e2e",
            "真实模型完整闭环",
            "本分支未执行",
            "构建与冒烟不能替代视频上传、ASR、LLM、引用播放的完整端到端验证。README.md 亦记录 Stage 7 尚无单次全绿证据。",
        ),
    ]:
        checks.append(
            {
                "id": ident,
                "title": title,
                "status": "未执行" if ident == "e2e" else "会话实测",
                "summary": summary,
                "source": "本次协作会话 / 上一轮运行检查" if ident != "e2e" else "README.md / 当前边界",
                "evidence": evidence,
            }
        )
    trace = [
        {
            "id": "handle",
            "title": "断开后关闭媒体句柄",
            "introduced": "未知",
            "fix": "169328b",
            "test": "169328b",
            "status": "未知",
            "summary": "修复与测试同次提交；未定位致错提交",
            "source": "tests/test_upload_video.py::test_disconnected_video_stream_closes_open_media_file",
            "evidence": git("show", "169328b", "--", "tests/test_upload_video.py"),
        },
        {
            "id": "index",
            "title": "共享冷却索引声明",
            "introduced": "4c15547（静态追溯）",
            "fix": "18133c8",
            "test": "18133c8",
            "status": "静态追溯",
            "summary": "模型漏声明索引；未在历史版本上复现",
            "source": "tests/test_schema_alignment.py::test_shared_model_cooldown_deadline_index_is_declared",
            "evidence": git(
                "show", "18133c8", "--", "tests/test_schema_alignment.py", "src/videoclip/models.py"
            ),
        },
        {
            "id": "overload",
            "title": "503 共享冷却",
            "introduced": "未知",
            "fix": "aef2774",
            "test": "aef2774（补充）",
            "status": "未知",
            "summary": "有根因与修复记录；未标明致错提交",
            "source": ".scratch/summary-model-overload-20261014/forensics.md",
            "evidence": "503 未进入共享冷却保护；修复提交补充客户端、Worker 与恢复测试。原始根因记录位于上述文件；这不证明某次供应商请求的响应头内容。",
        },
        {
            "id": "password",
            "title": "账户密码哈希验证",
            "introduced": "不适用",
            "fix": "不适用",
            "test": "3015cca",
            "status": "功能测试",
            "summary": "随功能新增；并非每条测试都来自历史 Bug",
            "source": "tests/test_security.py::test_password_hash_is_argon2id_and_session_hash_is_one_way",
            "evidence": git(
                "log",
                "--reverse",
                "--format=%h %s",
                "-S",
                "def test_password_hash_is_argon2id_and_session_hash_is_one_way",
                "--",
                "tests/test_security.py",
            ),
        },
    ]
    inventory = []
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        funcs = [
            n
            for n in ast.parse(path.read_text(encoding="utf-8")).body
            if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef) and n.name.startswith("test_")
        ]
        inventory.append({"file": path.relative_to(ROOT).as_posix(), "functions": len(funcs)})
    return {
        "branch": git("branch", "--show-current"),
        "base": base,
        "head": head,
        "generated": datetime.now(UTC).isoformat(timespec="seconds"),
        "changes": changes,
        "checks": checks,
        "trace": trace,
        "inventory": inventory,
        "stages": stages,
        "backendSeconds": backend[1],
        "commits": git("log", "--format=%h %s", f"{base}..{head}"),
        "scope": "产品修复快照 55cbc32 → 9848138；不包含工作台自身提交。实测均是历史快照，不代表当前实时状态。",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--evidence-root", type=Path, default=ROOT / "data/project-rebuild/20261223-093048-1328655a"
    )
    parser.add_argument("--output", type=Path, default=HERE / "index.html")
    args = parser.parse_args()
    data = json.dumps(build(args.evidence_root), ensure_ascii=False).replace("<", "\\u003c")
    args.output.write_text(
        (HERE / "template.html").read_text(encoding="utf-8").replace("__REVIEW_DATA__", data),
        encoding="utf-8",
    )
    print(f"Generated {args.output}")
