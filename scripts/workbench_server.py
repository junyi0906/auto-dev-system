#!/usr/bin/env python3
"""
workbench_server.py — 本地 HTTP 服务器，供网页工作台使用
端口: 18912
"""
import http.server, json, subprocess, os, urllib.parse
from http.server import HTTPServer

WORKSPACE = "/Users/mima1234/.openclaw/workspace"
PORT = 18912

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # silence logs

    def do_GET(self):
        if self.path == "/" or self.path == "/workbench.html":
            # Serve HTML
            path = f"{WORKSPACE}/workbench.html"
            try:
                with open(path, 'rb') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(content)
            except FileNotFoundError:
                self.send_error(404, "workbench.html not found")
            return

        if self.path == "/render":
            # Run render script and return structured JSON
            try:
                result = subprocess.run(
                    ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
                    capture_output=True, text=True, cwd=WORKSPACE,
                    env={**os.environ, "WORKSPACE": WORKSPACE}, timeout=15
                )
                text = result.stdout
                
                # Parse text into structured data
                data = json.loads(text)  # render_workbench.py now outputs structured JSON directly
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(data, ensure_ascii=False).encode())
            except Exception as e:
                self.send_error(500, str(e))
            return

        if self.path.startswith("/control"):
            # Parse command
            parsed = urllib.parse.urlparse(self.path)
            params = dict(urllib.parse.parse_qsl(parsed.query))
            cmd = params.get("cmd", "")
            text = params.get("text", "")
            
            try:
                if cmd == "refresh":
                    result = subprocess.run(
                        ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
                        capture_output=True, text=True, cwd=WORKSPACE,
                        env={**os.environ, "WORKSPACE": WORKSPACE}, timeout=15
                    )
                    output = result.stdout
                elif text:
                    result = subprocess.run(
                        ["python3", f"{WORKSPACE}/scripts/workbench_control.py"],
                        input=text, capture_output=True, text=True, cwd=WORKSPACE,
                        env={**os.environ, "WORKSPACE": WORKSPACE}, timeout=10
                    )
                    output = result.stdout
                    # Also re-render
                    result2 = subprocess.run(
                        ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
                        capture_output=True, text=True, cwd=WORKSPACE,
                        env={**os.environ, "WORKSPACE": WORKSPACE}, timeout=15
                    )
                    output += "\n" + result2.stdout
                else:
                    output = "请输入指令"
                
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(output.encode())
            except Exception as e:
                self.send_error(500, str(e))
            return

        self.send_error(404)

    def _parse_text(self, text):
        """Parse the text output into structured data"""
        lines = text.split('\n')
        data = {
            "workflow": "idle",
            "feature_title": "",
            "current_task_id": "",
            "current_task_title": "",
            "next_task_id": "",
            "next_task_title": "",
            "next_task_reason": "",
            "waiting_human": False,
            "waiting_since": "",
            "updated_at": "",
            "step_output": "",
            "task_pool_raw": "",
            "timeline_raw": "",
        }
        current_section = None
        section_content = []
        
        for line in lines:
            stripped = line.strip()
            
            # Section headers
            if stripped.startswith('【区域1】'):
                current_section = 'area1'
                continue
            elif stripped.startswith('【区域2】'):
                data["step_output"] = '\n'.join(section_content).strip()
                current_section = 'area2'
                section_content = []
                continue
            elif stripped.startswith('【区域3】'):
                current_section = 'area3'
                continue
            elif stripped.startswith('【区域4】'):
                data["task_pool_raw"] = '\n'.join(section_content).strip()
                current_section = 'area4'
                section_content = []
                continue
            elif stripped.startswith('【区域5】'):
                data["timeline_raw"] = '\n'.join(section_content).strip()
                current_section = 'area5'
                section_content = []
                continue
            elif stripped.startswith('==='):
                current_section = None
                continue
            
            if current_section == 'area1':
                section_content.append(stripped)
                if '状态:' in stripped:
                    val = stripped.split('状态:')[1].strip() if '状态:' in stripped else ''
                    if '待命' in val: data["workflow"] = "idle"
                    elif '执行中' in val: data["workflow"] = "executing"
                    elif '暂停' in val: data["workflow"] = "paused"
                    elif '完成' in val: data["workflow"] = "completed"
                    elif '等待确认' in val: data["workflow"] = "waiting_confirmation"
                if 'Feature:' in stripped:
                    parts = stripped.split('Feature:')[1].strip().split('|')
                    data["feature_title"] = parts[0].strip() if parts else ''
                if '当前任务:' in stripped:
                    val = stripped.split('当前任务:')[1].strip() if '当前任务:' in stripped else ''
                    parts = val.split('|')
                    data["current_task_id"] = parts[0].strip() if parts else ''
                    data["current_task_title"] = parts[1].strip() if len(parts) > 1 else ''
                if '下一个任务:' in stripped:
                    val = stripped.split('下一个任务:')[1].strip() if '下一个任务:' in stripped else ''
                    parts = val.split('|')
                    data["next_task_id"] = parts[0].strip() if parts else ''
                    data["next_task_title"] = parts[1].strip() if len(parts) > 1 else ''
                if '选择原因:' in stripped:
                    data["next_task_reason"] = stripped.split('选择原因:')[1].strip() if '选择原因:' in stripped else ''
                if '最近更新:' in stripped:
                    data["updated_at"] = stripped.split('最近更新:')[1].strip() if '最近更新:' in stripped else ''
                if '等待人工确认' in stripped or '等待确认' in stripped:
                    data["waiting_human"] = True
                    
            elif current_section in ('area3', 'area4', 'area5'):
                section_content.append(stripped)
        
        # Close last sections
        if current_section == 'area3':
            data["task_pool_raw"] = '\n'.join(section_content).strip()
        elif current_section == 'area4':
            data["timeline_raw"] = '\n'.join(section_content).strip()
        
        return data

if __name__ == "__main__":
    print(f"🚀 工作台服务器启动: http://localhost:{PORT}")
    print(f"📱 打开浏览器访问: http://localhost:{PORT}/workbench.html")
    print(f"按 Ctrl+C 停止")
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    server.serve_forever()
