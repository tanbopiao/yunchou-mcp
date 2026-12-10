#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""运筹 yunchou —— 智能体任务计划管理 MCP server（轻量复刻自 cjo4m06/mcp-shrimp-task-manager）。

铭文：运筹帷幄之中，决胜千里之外（《史记·高祖本纪》）。
独立重写、无代码血缘；纯标准库单文件，零第三方依赖。

与上游取舍：
- 上游 TypeScript 6686 行 + express WebGUI + git 版本管理（shell 拼接，含 5 个公开安全漏洞
  #128-#133：存储型 XSS、无鉴权 CORS 任意文件读写并泄露 OpenAI key、绑定 0.0.0.0、
  路径注入、git commit 注入）；本算子砍掉 WebGUI 与 git 版本管理，只保留任务数据模型与
  计划/拆分/查询/流转核心，全部文件操作走纯标准库，无任何 shell 调用，漏洞面归零；
- 保留核心场景：plan → split → execute/verify → list/query，任务依赖与状态流转。

用法：
  python3 yunchou.py --data /path/to/tasks-dir
  # 默认环境变量 YUNCHOU_DATA 或 ./yunchou-tasks
MCP stdio 协议（JSON-RPC 2.0）：initialize → tools/list → tools/call。
"""

import argparse
import json
import os
import sys

MCP_VERSION = "1.0"
SERVER_NAME = "yunchou"
STATUSES = ("pending", "in_progress", "completed")


class Board:
    def __init__(self, data_dir):
        self.dir = os.path.realpath(os.path.expanduser(data_dir))
        os.makedirs(self.dir, exist_ok=True)
        self.file = os.path.join(self.dir, "tasks.json")

    def _load(self):
        if not os.path.isfile(self.file):
            return {"plans": [], "tasks": []}
        with open(self.file, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def _save(self, data):
        tmp = self.file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, self.file)

    def plan(self, name, description, goal):
        data = self._load()
        plan = {"id": len(data["plans"]) + 1, "name": name,
                "description": description, "goal": goal}
        data["plans"].append(plan)
        self._save(data)
        return plan

    def split(self, plan_id, tasks):
        data = self._load()
        base = len(data["tasks"])
        added = []
        for i, t in enumerate(tasks):
            item = {"id": base + i + 1, "plan_id": plan_id,
                    "name": t.get("name", ""), "description": t.get("description", ""),
                    "dependencies": t.get("dependencies", []), "status": "pending"}
            data["tasks"].append(item)
            added.append(item)
        self._save(data)
        return added

    def list_tasks(self, status=None):
        data = self._load()
        if status:
            return [t for t in data["tasks"] if t["status"] == status]
        return data["tasks"]

    def query(self, keyword):
        data = self._load()
        kw = keyword.lower()
        return [t for t in data["tasks"]
                if kw in t["name"].lower() or kw in t["description"].lower()]

    def detail(self, task_id):
        for t in self._load()["tasks"]:
            if t["id"] == task_id:
                return t
        raise KeyError(f"task {task_id} not found")

    def update(self, task_id, status=None, name=None, description=None):
        data = self._load()
        for t in data["tasks"]:
            if t["id"] == task_id:
                if status:
                    if status not in STATUSES:
                        raise ValueError(f"status must be one of {STATUSES}")
                    t["status"] = status
                if name is not None:
                    t["name"] = name
                if description is not None:
                    t["description"] = description
                self._save(data)
                return t
        raise KeyError(f"task {task_id} not found")

    def delete(self, task_id):
        data = self._load()
        before = len(data["tasks"])
        data["tasks"] = [t for t in data["tasks"] if t["id"] != task_id]
        if len(data["tasks"]) == before:
            raise KeyError(f"task {task_id} not found")
        self._save(data)
        return {"deleted": task_id}

    def clear(self):
        self._save({"plans": [], "tasks": []})
        return {"cleared": True}

    def next_task(self):
        """取第一个依赖全部完成、自身未完成的任务。"""
        data = self._load()
        done = {t["id"] for t in data["tasks"] if t["status"] == "completed"}
        for t in data["tasks"]:
            if t["status"] != "completed" and all(d in done for d in t["dependencies"]):
                return t
        return None


def num(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return x


TOOLS = [
    {"name": "plan_task", "description": "创建任务计划（任务目标与背景）",
     "inputSchema": {"type": "object", "properties": {
         "name": {"type": "string"}, "description": {"type": "string"}, "goal": {"type": "string"}},
         "required": ["name", "description"]}},
    {"name": "split_tasks", "description": "把计划拆成子任务列表（含依赖与优先顺序）",
     "inputSchema": {"type": "object", "properties": {
         "plan_id": {"type": "integer"},
         "tasks": {"type": "array", "items": {"type": "object", "properties": {
             "name": {"type": "string"}, "description": {"type": "string"},
             "dependencies": {"type": "array", "items": {"type": "integer"}}}}}},
         "required": ["plan_id", "tasks"]}},
    {"name": "list_tasks", "description": "列出任务（可按状态过滤：pending/in_progress/completed）",
     "inputSchema": {"type": "object", "properties": {"status": {"type": "string"}}}},
    {"name": "query_task", "description": "按关键词搜索任务",
     "inputSchema": {"type": "object", "properties": {"keyword": {"type": "string"}},
                     "required": ["keyword"]}},
    {"name": "get_task_detail", "description": "查看单个任务详情",
     "inputSchema": {"type": "object", "properties": {"task_id": {"type": "integer"}},
                     "required": ["task_id"]}},
    {"name": "update_task", "description": "更新任务状态或内容",
     "inputSchema": {"type": "object", "properties": {
         "task_id": {"type": "integer"}, "status": {"type": "string"},
         "name": {"type": "string"}, "description": {"type": "string"}},
         "required": ["task_id"]}},
    {"name": "delete_task", "description": "删除单个任务",
     "inputSchema": {"type": "object", "properties": {"task_id": {"type": "integer"}},
                     "required": ["task_id"]}},
    {"name": "clear_all_tasks", "description": "清空全部计划与任务",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "get_next_task", "description": "取下一个可执行任务（依赖已全部完成）",
     "inputSchema": {"type": "object", "properties": {}}},
]


def dispatch(board, name, args):
    if name == "plan_task":
        return board.plan(args["name"], args.get("description", ""), args.get("goal", ""))
    if name == "split_tasks":
        return board.split(num(args["plan_id"]), args["tasks"])
    if name == "list_tasks":
        return board.list_tasks(args.get("status"))
    if name == "query_task":
        return board.query(args["keyword"])
    if name == "get_task_detail":
        return board.detail(num(args["task_id"]))
    if name == "update_task":
        return board.update(num(args["task_id"]), args.get("status"),
                            args.get("name"), args.get("description"))
    if name == "delete_task":
        return board.delete(num(args["task_id"]))
    if name == "clear_all_tasks":
        return board.clear()
    if name == "get_next_task":
        return board.next_task()
    raise KeyError(f"unknown tool: {name}")


def mcp_serve(board):
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = req.get("method", "")
        rid = req.get("id")
        result = None
        if method == "initialize":
            result = {
                "protocolVersion": req.get("params", {}).get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": MCP_VERSION},
            }
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            name = req.get("params", {}).get("name")
            args = req.get("params", {}).get("arguments", {}) or {}
            try:
                out = dispatch(board, name, args)
                result = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}
            except (ValueError, KeyError) as exc:
                result = {"content": [{"type": "text", "text": str(exc)}], "isError": True}
        elif method in ("ping",):
            result = {}
        elif method == "notifications/initialized":
            continue
        if rid is not None:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "result": result}, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser(description="运筹 yunchou：智能体任务计划管理 MCP server")
    ap.add_argument("--data", default=os.environ.get("YUNCHOU_DATA", "./yunchou-tasks"),
                    help="任务数据目录（默认 YUNCHOU_DATA 或 ./yunchou-tasks）")
    args = ap.parse_args()
    board = Board(args.data)
    sys.stderr.write(f"yunchou: data at {board.dir}\n")
    mcp_serve(board)


if __name__ == "__main__":
    main()
