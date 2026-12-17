"""Shared-memory store abstraction for Guardian Agents.

Two backends:
- LocalJSONMemory: works today, no credentials. One JSON file shared by
  every agent instance — this is the local stand-in for a Meko datapack.
- MekoMemory: the real Meko MCP context layer (datapack
  ``guardian-agents``). Transport is either a direct MCP-over-HTTPS
  client authenticated with MEKO_API_KEY from the environment, or an
  external MCP client command (MEKO_MCP_CLIENT) that injects its own
  credential, so no key ever lives in this repo or in chat.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import threading
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


def hash_identifier(value: str) -> str:
    """Hash a phone number / identifier before it ever touches memory.

    Numbers get spoofed and innocent people own them, so raw numbers are
    never stored — only a salted SHA-256 digest, enough to recognise a
    repeat sender without doxxing anyone.
    """
    normalized = "".join(ch for ch in value if ch.isdigit() or ch == "+")
    return hashlib.sha256(("guardian-agents:" + normalized).encode()).hexdigest()[:16]


class MemoryStore(ABC):
    """The one shared memory every Guardian Agent reads and writes."""

    @abstractmethod
    def add_case(self, case: dict[str, Any]) -> None:
        """Persist a worked case (signals, verdict, trace)."""

    @abstractmethod
    def all_cases(self) -> list[dict[str, Any]]:
        """Return every remembered case."""

    @abstractmethod
    def search(self, keywords: list[str]) -> list[dict[str, Any]]:
        """Return cases whose stored text mentions any keyword."""


class LocalJSONMemory(MemoryStore):
    """JSON-file backend. All agent instances pointing at the same path
    share one memory — the local proof of the shared-datapack idea."""

    def __init__(self, path: str | Path = "guardian_memory.json") -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        if not self.path.exists():
            self._write([])

    def _read(self) -> list[dict[str, Any]]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _write(self, cases: list[dict[str, Any]]) -> None:
        self.path.write_text(json.dumps(cases, indent=2), encoding="utf-8")

    def add_case(self, case: dict[str, Any]) -> None:
        with self._lock:
            cases = self._read()
            cases.append(case)
            self._write(cases)

    def all_cases(self) -> list[dict[str, Any]]:
        return self._read()

    def search(self, keywords: list[str]) -> list[dict[str, Any]]:
        lowered = [k.lower() for k in keywords if k]
        hits = []
        for case in self._read():
            blob = json.dumps(case).lower()
            if any(k in blob for k in lowered):
                hits.append(case)
        return hits


CASE_MARKER = "GUARDIAN_CASE_JSON:"
DEFAULT_ENDPOINT = "https://mcp.mekodata.ai/mcp"
DEFAULT_DATAPACK_NAME = "guardian-agents"
AGENT_ID = "guardian-agents"
USER_AGENT = "meko-mcp-installer/1.0 guardian-agents/0.1"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # noqa: D102
        raise RuntimeError("redirect refused on authenticated Meko request")


def _parse_tool_text(result: Any) -> Any:
    """Unwrap an MCP tools/call result into its JSON payload."""
    if isinstance(result, dict) and result.get("isError"):
        raise RuntimeError(f"Meko tool error: {str(result)[:300]}")
    content = result.get("content") if isinstance(result, dict) else None
    if isinstance(content, list):
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                text = item.get("text") or ""
                try:
                    payload = json.loads(text)
                except json.JSONDecodeError:
                    return text
                if isinstance(payload, dict) and payload.get("error"):
                    raise RuntimeError(f"Meko tool error: {payload['error']}")
                return payload
    return result


def _extract_cases(payload: Any) -> list[dict[str, Any]]:
    """Pull Guardian case dicts out of memory_search / memory_get_all."""
    rows: list[Any] = []
    if isinstance(payload, dict):
        rows = payload.get("results") or payload.get("memories") or []
    elif isinstance(payload, list):
        rows = payload
    cases = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        text = row.get("memory") or row.get("data") or row.get("text") or ""
        if CASE_MARKER not in text:
            continue
        blob = text.split(CASE_MARKER, 1)[1].strip()
        try:
            case = json.loads(blob)
        except json.JSONDecodeError:
            continue
        if isinstance(case, dict) and case.get("case_id"):
            cases.append(case)
    return cases


class _DirectMcpTransport:
    """Minimal Streamable-HTTP MCP client using MEKO_API_KEY from env.

    For public-repo users running Guardian Agents outside Muse. The key
    is read from the environment at call time, sent only as a Bearer
    header to the configured endpoint, and never logged or stored.
    """

    def __init__(self, endpoint: str, api_key: str) -> None:
        self.endpoint = endpoint
        self._api_key = api_key
        self._session: str | None = None
        self._seq = 0
        self._opener = urllib.request.build_opener(_NoRedirect())

    def _send(self, method: str, params: dict, notification: bool = False) -> Any:
        self._seq += 1
        body: dict[str, Any] = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notification:
            body["id"] = self._seq
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self._api_key}",
            "User-Agent": USER_AGENT,
        }
        if self._session:
            headers["Mcp-Session-Id"] = self._session
        request = urllib.request.Request(
            self.endpoint, data=json.dumps(body).encode(),
            headers=headers, method="POST",
        )
        try:
            with self._opener.open(request, timeout=45) as response:
                session = response.headers.get("Mcp-Session-Id")
                if session:
                    self._session = session
                if notification:
                    return None
                raw = response.read().decode()
        except urllib.error.HTTPError as error:
            raise RuntimeError(
                f"Meko MCP returned HTTP {error.code}; not replayed"
            ) from None
        # Response is JSON or an SSE stream of JSON-RPC messages.
        messages = []
        if raw.lstrip().startswith("{"):
            messages.append(json.loads(raw))
        else:
            for line in raw.splitlines():
                if line.startswith("data:"):
                    messages.append(json.loads(line[5:].strip()))
        for message in messages:
            if message.get("id") == self._seq:
                if "error" in message:
                    raise RuntimeError("Meko MCP returned a JSON-RPC error")
                return message.get("result")
        raise RuntimeError("Meko MCP returned no matching result")

    def call(self, name: str, arguments: dict) -> Any:
        if self._session is None and self._seq == 0:
            self._send("initialize", {
                "protocolVersion": "2025-06-18", "capabilities": {},
                "clientInfo": {"name": "guardian-agents", "version": "0.1"},
            })
            self._send("notifications/initialized", {}, notification=True)
        return _parse_tool_text(
            self._send("tools/call", {"name": name, "arguments": arguments})
        )


class _SubprocessMcpTransport:
    """Delegate to an external MCP client command that owns credentials.

    Used inside Muse, where the Meko key lives in the registered
    ``custom.meko`` connection and the connector client injects a
    surrogate. This process never sees the raw key.
    """

    def __init__(self, command: list[str]) -> None:
        self.command = command

    def call(self, name: str, arguments: dict) -> Any:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        ) as handle:
            json.dump(arguments, handle)
            args_path = handle.name
        try:
            proc = subprocess.run(
                [*self.command, "call-tool", "--name", name,
                 "--arguments-file", args_path],
                capture_output=True, text=True, timeout=90,
            )
        finally:
            os.unlink(args_path)
        if proc.returncode != 0:
            raise RuntimeError(
                f"Meko client failed for {name}: {proc.stderr.strip()[:300]}"
            )
        return _parse_tool_text(json.loads(proc.stdout))


def _default_transport() -> Any:
    """MEKO_API_KEY direct client, else MEKO_MCP_CLIENT, else Muse client."""
    api_key = os.environ.get("MEKO_API_KEY")
    if api_key:
        return _DirectMcpTransport(
            os.environ.get("MEKO_ENDPOINT", DEFAULT_ENDPOINT), api_key
        )
    client_cmd = os.environ.get("MEKO_MCP_CLIENT")
    if client_cmd:
        return _SubprocessMcpTransport(client_cmd.split())
    muse_client = (
        Path.home() / "workspace/custom-connectors/custom.meko/bin/client.py"
    )
    if muse_client.exists():
        return _SubprocessMcpTransport([sys.executable, str(muse_client)])
    raise RuntimeError(
        "No Meko transport configured. Set MEKO_API_KEY (and optionally "
        "MEKO_ENDPOINT) in the environment, or MEKO_MCP_CLIENT to an MCP "
        "client command. Use LocalJSONMemory until then."
    )


class MekoMemory(MemoryStore):
    """Shared memory in a real Meko datapack, via MCP tools.

    Mapping (ContextCon judging: use of Meko, 30%):
    - add_case  -> memory_add (case JSON embedded in memory text,
      verdict metadata attached) + conversation_add_message trace turn
    - search    -> memory_search (hybrid semantic + keyword, cross-agent)
    - all_cases -> memory_get_all (paged)
    - conversation_create per team session nests decision traces.

    Senders are hashed before storage (see hash_identifier); demo data
    is synthetic. The datapack is resolved by MEKO_DATAPACK_ID, else by
    name (MEKO_DATAPACK_NAME, default ``guardian-agents``) via
    datapack_list, created only if missing.
    """

    def __init__(
        self,
        datapack_id: str | None = None,
        datapack_name: str | None = None,
        transport: Any = None,
    ) -> None:
        self.transport = transport or _default_transport()
        self.datapack_name = (
            datapack_name
            or os.environ.get("MEKO_DATAPACK_NAME", DEFAULT_DATAPACK_NAME)
        )
        self.datapack_id = datapack_id or os.environ.get("MEKO_DATAPACK_ID")
        self._conversation_id: str | None = None
        self._ensure_datapack()

    # -- plumbing -----------------------------------------------------
    def _call(self, name: str, arguments: dict) -> Any:
        return self.transport.call(name, arguments)

    def _bootstrap_conversation(self) -> str:
        result = self._call("conversation_create", {
            "agent_id": AGENT_ID, "title": "Guardian Agents session",
        })
        return str(result["id"])

    def _ensure_datapack(self) -> None:
        if self.datapack_id:
            return
        conversation_id = self._bootstrap_conversation()
        packs = self._call("datapack_list", {
            "conversation_id": conversation_id, "query": self.datapack_name,
        })
        for pack in packs if isinstance(packs, list) else []:
            if pack.get("datapack_name") == self.datapack_name:
                self.datapack_id = pack["datapack_id"]
                return
        created = self._call("datapack_create", {
            "name": self.datapack_name,
            "description": (
                "Guardian Agents: six agents sharing memory of synthetic "
                "scam scripts. Hashed senders only, no raw numbers."
            ),
            "conversation_id": conversation_id,
        })
        self.datapack_id = created["datapack_id"]

    @property
    def conversation_id(self) -> str:
        if self._conversation_id is None:
            result = self._call("conversation_create", {
                "agent_id": AGENT_ID,
                "title": "Guardian Agents investigation session",
                "datapack_id": self.datapack_id,
            })
            self._conversation_id = str(result["id"])
        return self._conversation_id

    def _base_args(self) -> dict[str, Any]:
        return {
            "conversation_id": self.conversation_id,
            "agent_id": AGENT_ID,
            "datapack_id": self.datapack_id,
        }

    # -- MemoryStore --------------------------------------------------
    def add_case(self, case: dict[str, Any]) -> None:
        signals = case.get("signals") or {}
        summary = (
            f"Guardian Agents case {case.get('case_id')}: "
            f"kind={case.get('kind')} source={case.get('source', 'report')} "
            f"verdict={case.get('verdict')} "
            f"score={case.get('score')} brands={signals.get('brands')} "
            f"urgency={signals.get('urgency')} "
            f"rat_permissions={signals.get('rat_permissions')} "
            f"app={signals.get('app_name')} synthetic={case.get('synthetic')}. "
            f"{CASE_MARKER} {json.dumps(case, separators=(',', ':'))}"
        )
        self._call("memory_add", {
            **self._base_args(),
            "text": summary,
            "metadata": json.dumps({
                "guardian_case_id": case.get("case_id"),
                "source": case.get("source", "report"),
                "verdict": case.get("verdict"),
                "synthetic": bool(case.get("synthetic")),
            }),
        })
        # Decision-trace turn in the datapack conversation (best effort:
        # the memory above is the source of truth).
        try:
            self._call("conversation_add_message", {
                **self._base_args(),
                "input": f"Investigate report (kind={case.get('kind')}, "
                         f"sender_hash={case.get('sender_hash')})",
                "output": f"{case.get('verdict')} (score {case.get('score')}): "
                          f"{case.get('warning')}",
                "reasoning": " ".join(case.get("trace") or [])[:1500],
            })
        except RuntimeError:
            pass

    def all_cases(self) -> list[dict[str, Any]]:
        cases: list[dict[str, Any]] = []
        page = 1
        while True:
            payload = self._call("memory_get_all", {
                **self._base_args(), "page": page, "page_size": 100,
            })
            cases.extend(_extract_cases(payload))
            total_pages = (
                payload.get("total_pages", 1) if isinstance(payload, dict) else 1
            )
            if page >= total_pages:
                return cases
            page += 1

    def search(self, keywords: list[str]) -> list[dict[str, Any]]:
        query = " ".join(k for k in keywords if k).strip()
        if not query:
            return []
        payload = self._call("memory_search", {
            **self._base_args(), "query": f"guardian scam case {query}",
            "limit": 20,
        })
        hits = _extract_cases(payload)
        if hits:
            return hits
        # Semantic search can miss exact script words; fall back to a
        # keyword scan of the datapack so matching stays deterministic.
        lowered = [k.lower() for k in keywords if k]
        return [
            case for case in self.all_cases()
            if any(k in json.dumps(case).lower() for k in lowered)
        ]


def default_memory(path: str | Path = "guardian_memory.json") -> MemoryStore:
    """Meko when configured (env key/client or Muse connector), else local.

    Set GUARDIAN_MEMORY=local to force the JSON backend (tests/demo),
    GUARDIAN_MEMORY=meko to require Meko.
    """
    mode = os.environ.get("GUARDIAN_MEMORY", "").lower()
    if mode == "local":
        return LocalJSONMemory(path)
    if mode == "meko" or os.environ.get("MEKO_API_KEY") or os.environ.get(
        "MEKO_MCP_CLIENT"
    ):
        return MekoMemory()
    muse_client = (
        Path.home() / "workspace/custom-connectors/custom.meko/bin/client.py"
    )
    if muse_client.exists():
        return MekoMemory()
    return LocalJSONMemory(path)
