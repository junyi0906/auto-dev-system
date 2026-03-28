#!/usr/bin/env python3
"""
auto_develop.py — 通用无限自动化开发系统 入口

用法:
  python3 ad.py                    # 运行一次循环（任意项目）
  python3 ad.py --review           # 查看审核队列
  python3 ad.py --approve <id>     # 批准变更（id必须为8位[a-z0-9]）
  python3 ad.py --reject <id>      # 拒绝变更
  python3 ad.py --status           # 查看状态
  python3 ad.py --list             # 列出所有变更请求
  python3 ad.py --daemon           # 后台运行主循环（任意项目）

安全修复：
- daemon 锁在 cmd_run 内部管理，不与 main() 冲突
- workspace 项目走独立引擎实例，不走 engine_main() 死循环
- cmd_run 始终运行一次循环，不进入无限循环
"""

import sys
import json
import argparse
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))

from auto_develop.core import (
    AutoDevelopEngine, ChangeRequest, SafetyPolicy,
    ChangeExecutor, PROJECT_ROOT, WORKSPACE, REVIEW_QUEUE_DIR,
    get_session, log, acquire_lock, release_lock, main as engine_main,
    validate_request_id
)
from auto_develop.cyber_cosmos import register_to_engine, CYBER_ROOT


def cmd_review():
    pending = ChangeRequest.load_pending()
    if not pending:
        log("📝 审核队列为空", "INFO")
        return
    log(f"📝 待审核变更 ({len(pending)}个):", "REVIEW")
    print()
    for cr in pending:
        print(f"  ID: {cr.id}")
        print(f"  文件: {cr.file_path}")
        print(f"  描述: {cr.description}")
        print(f"  风险: {cr.risk}")
        print(f"  创建: {cr.created_at}")
        print()


def cmd_list():
    all_files = list(REVIEW_QUEUE_DIR.glob("*.json"))
    if not all_files:
        log("暂无变更记录", "INFO")
        return
    log(f"📋 变更记录 ({len(all_files)}个):", "INFO")
    for path in sorted(all_files):
        try:
            data = json.loads(path.read_text())
            icons = {"pending": "⏳", "approved": "✅",
                     "rejected": "❌", "applied": "⚡"}
            icon = icons.get(data["status"], "?")
            print(f"  {icon} [{data['id']}] {data['description'][:50]} "
                  f"({data.get('risk','?')}) - {data['status']}")
        except Exception:
            print(f"  ⚠️  损坏记录: {path.name}")


def cmd_approve(request_id: str, auto_confirm: bool = False):
    ok, err = validate_request_id(request_id)
    if not ok:
        log(f"request_id 格式非法: {err}", "ERROR")
        return

    cr = ChangeRequest.load(request_id)
    if not cr:
        log(f"未找到变更: {request_id}", "ERROR")
        return

    if cr.status != "pending":
        log(f"变更状态不是pending: {cr.status}", "WARN")
        return

    # 高风险操作：打印变更详情，要求确认（非 TTY 环境必须加 --yes）
    print(f"\n{'='*50}")
    print(f"📋 变更详情:")
    print(f"  ID:       {cr.id}")
    print(f"  文件:     {cr.file_path}")
    print(f"  类型:     {cr.change_type}")
    print(f"  描述:     {cr.description}")
    print(f"  风险:     {cr.risk}")
    print(f"  创建:     {cr.created_at}")
    print(f"{'='*50}")

    if not auto_confirm:
        if sys.stdin.isatty():
            try:
                resp = input("\n⚠️  确认执行此变更？(y/N): ").strip().lower()
                if resp not in ("y", "yes"):
                    log("已取消", "WARN")
                    return
            except (EOFError, OSError):
                log("非交互模式，请加 --yes 参数", "ERROR")
                return
        else:
            log("非交互模式，请加 --yes 参数", "ERROR")
            return

    log(f"✅ 批准变更: {cr.description}", "OK")
    cr.status = "approved"
    cr.approved_at = __import__('datetime').datetime.now().isoformat()
    cr.save()

    proj_root = cr.project_root or PROJECT_ROOT
    is_workspace = str(proj_root) == str(WORKSPACE)
    safety = SafetyPolicy(require_whitelist=is_workspace)
    executor = ChangeExecutor(safety, proj_root)
    ok, msg = executor.execute(cr, cycle=0)
    if ok:
        log("✅ 执行成功", "OK")
    else:
        log(f"❌ 执行失败: {msg}", "ERROR")


def cmd_reject(request_id: str, auto_confirm: bool = False):
    ok, err = validate_request_id(request_id)
    if not ok:
        log(f"request_id 格式非法: {err}", "ERROR")
        return

    cr = ChangeRequest.load(request_id)
    if not cr:
        log(f"未找到变更: {request_id}", "ERROR")
        return

    if cr.status != "pending":
        log(f"变更状态不是pending: {cr.status}", "WARN")
        return

    if not auto_confirm:
        if sys.stdin.isatty():
            try:
                resp = input(f"\n⚠️  确认拒绝: {cr.description[:40]}？(y/N): ").strip().lower()
                if resp not in ("y", "yes"):
                    log("已取消", "WARN")
                    return
            except (EOFError, OSError):
                log("非交互模式，请加 --yes 参数", "ERROR")
                return
        else:
            log("非交互模式，请加 --yes 参数", "ERROR")
            return

    log(f"❌ 拒绝变更: {cr.description}", "WARN")
    cr.status = "rejected"
    cr.save()


def cmd_status():
    sess = get_session()
    pending = ChangeRequest.load_pending()
    print(f"""
╔══════════════════════════════════════╗
║  无限自动化开发系统 状态               ║
╠══════════════════════════════════════╣
║  循环: #{sess.get('cycle', 0)}                           ║
║  总变更: {sess.get('total_changes', 0)}                         ║
║  待审核: {len(pending)}                             ║
║  上次变更: {sess.get('last_change_time', '无')}  ║
╠══════════════════════════════════════╣
║  暂停: touch {PROJECT_ROOT}/AUTO_DEVELOP_PAUSE  ║
║  解暂停: rm {PROJECT_ROOT}/AUTO_DEVELOP_PAUSE    ║
╚══════════════════════════════════════╝
    """)


def cmd_run(project: str = "cyber-cosmos", daemon: bool = False):
    """
    运行开发循环。

    daemon=True 时：
    - 获取锁，防止多实例同时运行
    - 调用 engine_main() 进入无限循环
    - 函数内部获取/释放锁，不依赖 main() 的锁管理

    daemon=False 时：
    - 不获取锁（CLI 单次调用）
    - 只运行一次循环，不进入无限循环
    - 任意项目均走此路径
    """
    if daemon:
        # daemon 模式的锁在 engine_main() 内部管理
        # main() 不在此之前获取锁，避免双重加锁冲突
        if project == "cyber-cosmos":
            engine = AutoDevelopEngine(project_root=CYBER_ROOT)
            register_to_engine(engine)
            engine.project_root = CYBER_ROOT
            log("🚀 Daemon 模式启动: cyber-cosmos", "INFO")
            _run_daemon_engine(engine, CYBER_ROOT)
        else:
            # workspace 或其他项目
            config_path = WORKSPACE / "auto_develop_config.json"
            engine = AutoDevelopEngine(
                project_root=WORKSPACE,
                config_path=config_path if config_path.exists() else None
            )
            log("🚀 Daemon 模式启动: workspace", "INFO")
            _run_daemon_engine(engine, WORKSPACE)
    else:
        # 单次循环模式（不获取锁，不进入无限循环）
        if project == "cyber-cosmos":
            engine = AutoDevelopEngine(project_root=CYBER_ROOT)
            register_to_engine(engine)
            engine.project_root = CYBER_ROOT
        else:
            config_path = WORKSPACE / "auto_develop_config.json"
            engine = AutoDevelopEngine(
                project_root=WORKSPACE,
                config_path=config_path if config_path.exists() else None
            )

        result = engine.develop_cycle(cycle=1)
        log(f"结果: {result}", "INFO")


def _run_daemon_engine(engine: AutoDevelopEngine, project_root: Path):
    """
    运行引擎的无限循环。
    锁在入口获取，出口释放。
    """
    if not acquire_lock():
        log("⛔ 无法获取锁，daemon 已在运行，退出", "ERROR")
        return
    try:
        from auto_develop.core import DEVELOP_INTERVAL, get_session
        import time as time_module
        cycle = get_session().get("cycle", 0)
        while True:
            cycle += 1
            try:
                result = engine.develop_cycle(cycle)
                log(f"循环 #{cycle}: {result['status']} | "
                    f"变更: {result.get('changes', 0)}", "INFO")
                time_module.sleep(DEVELOP_INTERVAL)
            except KeyboardInterrupt:
                log("⛔ 被用户中断，退出", "WARN")
                break
            except Exception as e:
                log(f"❌ 循环异常: {type(e).__name__}: {e}", "ERROR")
                import traceback; traceback.print_exc()
                time_module.sleep(60)
    finally:
        release_lock()


# ─── 入口 ──────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="无限自动化开发系统")
    parser.add_argument("--project", default="cyber-cosmos",
                        choices=["cyber-cosmos", "workspace"],
                        help="目标项目")
    parser.add_argument("--review", action="store_true", help="查看审核队列")
    parser.add_argument("--list", action="store_true", help="列出所有变更")
    parser.add_argument("--approve", metavar="ID", help="批准变更（8位[a-z0-9]）")
    parser.add_argument("--reject", metavar="ID", help="拒绝变更")
    parser.add_argument("--status", action="store_true", help="查看状态")
    parser.add_argument("--daemon", action="store_true",
                        help="后台运行主循环")
    parser.add_argument("--yes", action="store_true",
                        help="批准/拒绝时跳过确认提示（自动化场景必需）")

    args = parser.parse_args()

    if args.review:
        cmd_review()
    elif args.list:
        cmd_list()
    elif args.approve:
        cmd_approve(args.approve, auto_confirm=args.yes)
    elif args.reject:
        cmd_reject(args.reject, auto_confirm=args.yes)
    elif args.status:
        cmd_status()
    else:
        # 默认：运行一次循环（daemon 标志决定是否进入无限循环）
        cmd_run(args.project, daemon=args.daemon)


if __name__ == "__main__":
    main()
