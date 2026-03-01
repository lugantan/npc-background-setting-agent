from __future__ import annotations

import os

import requests
import streamlit as st

try:
    from frontend.config import (
        default_models,
        normalize_provider,
        parse_bool_flag,
        resolve_backend_settings,
        should_show_secret_notice,
    )
except ModuleNotFoundError:
    from config import (
        default_models,
        normalize_provider,
        parse_bool_flag,
        resolve_backend_settings,
        should_show_secret_notice,
    )
    from ui_state import (
        apply_rename_form_action,
        after_memory_write_failure,
        after_memory_write_success,
        apply_pending_memory_clear,
        apply_pending_npc_rename_clear,
        build_last_memory_caption,
        is_http_not_found,
        normalized_npc_options,
        should_refresh_memory_after_write,
        should_render_memory_panel,
    )
else:
    from frontend.ui_state import (
        apply_rename_form_action,
        after_memory_write_failure,
        after_memory_write_success,
        apply_pending_memory_clear,
        apply_pending_npc_rename_clear,
        build_last_memory_caption,
        is_http_not_found,
        normalized_npc_options,
        should_refresh_memory_after_write,
        should_render_memory_panel,
    )


def _init_session_state() -> None:
    defaults = default_models()

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "provider" not in st.session_state:
        st.session_state.provider = normalize_provider(os.getenv("MODEL_PROVIDER", "ollama"))
    if "model_name" not in st.session_state:
        provider = st.session_state.provider
        st.session_state.model_name = os.getenv(f"{provider.upper()}_MODEL", defaults[provider])
    if "last_provider" not in st.session_state:
        st.session_state.last_provider = st.session_state.provider
    if "npc_id" not in st.session_state:
        st.session_state.npc_id = ""
    if "npc_id_rename_to" not in st.session_state:
        st.session_state.npc_id_rename_to = ""
    if "show_npc_rename_form" not in st.session_state:
        st.session_state.show_npc_rename_form = False
    if "pending_clear_npc_rename_to" not in st.session_state:
        st.session_state.pending_clear_npc_rename_to = False
    if "pending_npc_id_switch" not in st.session_state:
        st.session_state.pending_npc_id_switch = None
    if "npc_rename_error" not in st.session_state:
        st.session_state.npc_rename_error = None
    if "memory_text" not in st.session_state:
        st.session_state.memory_text = "该 NPC 曾在北境战役中失去同伴。"
    if "memory_importance" not in st.session_state:
        st.session_state.memory_importance = 2
    if "last_memory_result" not in st.session_state:
        st.session_state.last_memory_result = None
    if "memory_write_error" not in st.session_state:
        st.session_state.memory_write_error = None
    if "pending_clear_memory_text" not in st.session_state:
        st.session_state.pending_clear_memory_text = False
    if "show_memory_entry" not in st.session_state:
        st.session_state.show_memory_entry = parse_bool_flag(os.getenv("SHOW_MEMORY_ENTRY"), default=True)
    if "memory_items" not in st.session_state:
        st.session_state.memory_items = []
    if "memory_total" not in st.session_state:
        st.session_state.memory_total = 0
    if "memory_fetch_error" not in st.session_state:
        st.session_state.memory_fetch_error = None
    if "memory_loaded_npc_id" not in st.session_state:
        st.session_state.memory_loaded_npc_id = None
    if "npc_options" not in st.session_state:
        st.session_state.npc_options = []
    if "npc_options_loaded" not in st.session_state:
        st.session_state.npc_options_loaded = False
    if "npc_list_error" not in st.session_state:
        st.session_state.npc_list_error = None
    if "world_group_id" not in st.session_state:
        st.session_state.world_group_id = "group_1"
    if "world_bind_group_id" not in st.session_state:
        st.session_state.world_bind_group_id = "group_1"
    if "world_docs" not in st.session_state:
        st.session_state.world_docs = []
    if "world_docs_loaded" not in st.session_state:
        st.session_state.world_docs_loaded = False
    if "world_docs_error" not in st.session_state:
        st.session_state.world_docs_error = None
    if "world_import_results" not in st.session_state:
        st.session_state.world_import_results = []
    if "current_npc_groups" not in st.session_state:
        st.session_state.current_npc_groups = []
    if "current_npc_group_loaded" not in st.session_state:
        st.session_state.current_npc_group_loaded = False
    if "world_text_input" not in st.session_state:
        st.session_state.world_text_input = ""


def _unset_badge(label: str) -> None:
    st.markdown(
        f"{label}: "
        "<span style='display:inline-block;padding:0.1rem 0.45rem;border-radius:0.45rem;"
        "background:#f1f3f5;color:#555;font-size:0.82rem;'>当前未设置</span>",
        unsafe_allow_html=True,
    )


def _load_npc_options(backend_url: str) -> None:
    try:
        r = requests.get(f"{backend_url}/npc/list", timeout=2)
        r.raise_for_status()
        data = r.json()
        st.session_state.npc_options = normalized_npc_options(data.get("items", []))
        st.session_state.npc_options_loaded = True
        st.session_state.npc_list_error = None
    except requests.RequestException as exc:
        st.session_state.npc_list_error = str(exc)


def main() -> None:
    backend_url, secret_status = resolve_backend_settings(
        os.getenv("BACKEND_URL"),
        lambda: st.secrets.get("backend_url"),
    )

    st.set_page_config(page_title="NPC_INFO_AGENT", layout="wide")
    st.title("NPC_INFO_AGENT")

    _init_session_state()

    if st.session_state.pending_npc_id_switch:
        st.session_state.npc_id = st.session_state.pending_npc_id_switch
        st.session_state.pending_npc_id_switch = None

    apply_pending_memory_clear(st.session_state)
    apply_pending_npc_rename_clear(st.session_state)
    if not st.session_state.npc_options_loaded:
        _load_npc_options(backend_url)

    provider_defaults = default_models()
    if st.session_state.provider != st.session_state.last_provider:
        current_provider = normalize_provider(st.session_state.provider)
        st.session_state.provider = current_provider
        st.session_state.model_name = os.getenv(
            f"{current_provider.upper()}_MODEL",
            provider_defaults[current_provider],
        )
        st.session_state.last_provider = current_provider

    npc_options = normalized_npc_options(st.session_state.npc_options)
    if npc_options and st.session_state.npc_id not in npc_options:
        st.session_state.npc_id = npc_options[0]
    if not npc_options:
        npc_options = [st.session_state.npc_id]

    toggle_rename_clicked = False
    rename_clicked = False
    cancel_rename_clicked = False
    with st.sidebar:
        st.subheader("配置")
        refresh_npc_clicked = st.button("刷新NPC列表")
        if refresh_npc_clicked:
            _load_npc_options(backend_url)
            npc_options = normalized_npc_options(st.session_state.npc_options)

        if npc_options:
            npc_id = st.selectbox("NPC ID", options=npc_options, key="npc_id", accept_new_options=True)
        else:
            npc_id = st.text_input("NPC ID", key="npc_id", placeholder="请输入NPC ID")
        toggle_rename_clicked = st.button("重命名当前NPC")
        if st.session_state.show_npc_rename_form:
            st.text_input("重命名当前NPC_ID为", key="npc_id_rename_to")
            rename_col1, rename_col2 = st.columns([1, 1])
            rename_clicked = rename_col1.button("确认修改ID")
            cancel_rename_clicked = rename_col2.button("取消")
        st.selectbox(
            "Provider",
            options=["ollama", "openai", "deepseek", "qwen", "anthropic"],
            key="provider",
        )
        model_name = st.text_input("模型名", key="model_name")
        st.checkbox("显示记忆入口", key="show_memory_entry")
        st.caption(f"后端地址: {backend_url}")
        st.caption(f"secret状态: {secret_status}")
        st.caption(f"当前模型: {st.session_state.provider}/{model_name}")
        if st.session_state.npc_list_error:
            st.caption("NPC列表加载失败，已回退手动输入/选择。")
        if should_show_secret_notice(secret_status, backend_url):
            st.info("未检测到 secret，已回退默认后端地址。")

    if apply_rename_form_action(st.session_state, toggle_rename_clicked, cancel_rename_clicked):
        st.rerun()

    if rename_clicked:
        new_id = st.session_state.npc_id_rename_to.strip()
        if not new_id:
            st.session_state.npc_rename_error = "新NPC_ID不能为空"
        elif new_id == npc_id:
            st.session_state.npc_rename_error = "新NPC_ID与当前ID相同"
        else:
            try:
                resp = requests.post(
                    f"{backend_url}/npc/rename",
                    json={"old_npc_id": npc_id, "new_npc_id": new_id},
                    timeout=20,
                )
                resp.raise_for_status()
                rename_data = resp.json()
                st.session_state.npc_options = sorted(set(st.session_state.npc_options + [new_id]))
                st.session_state.pending_npc_id_switch = new_id
                st.session_state.pending_clear_npc_rename_to = True
                st.session_state.show_npc_rename_form = False
                st.session_state.npc_rename_error = None
                st.success(
                    f"NPC_ID 已修改: {rename_data.get('old_npc_id')} -> {rename_data.get('new_npc_id')} "
                    f"(更新 {rename_data.get('updated', 0)} 条记忆)"
                )
                st.rerun()
            except requests.RequestException as exc:
                st.session_state.npc_rename_error = str(exc)

    if st.session_state.npc_rename_error:
        st.error(f"NPC_ID 修改失败: {st.session_state.npc_rename_error}")

    if st.session_state.memory_loaded_npc_id and st.session_state.memory_loaded_npc_id != npc_id:
        st.session_state.memory_items = []
        st.session_state.memory_total = 0
        st.session_state.memory_fetch_error = None
        st.session_state.memory_loaded_npc_id = None
        st.session_state.current_npc_groups = []
        st.session_state.current_npc_group_loaded = False

    st.subheader("对话")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("输入你想对 NPC 说的话")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        payload = {
            "npc_id": npc_id,
            "player_input": prompt,
            "provider": st.session_state.provider,
            "model_name": st.session_state.model_name,
        }
        try:
            r = requests.post(f"{backend_url}/npc/respond", json=payload, timeout=60)
            r.raise_for_status()
            data = r.json()
            answer = (
                f"{data['response']}\n\n"
                f"`模式: {data['behavior_mode']} | 好感度: {data['affinity']}`\n\n"
                f"行为解释: {data['reasoning_summary']}"
            )
        except requests.RequestException as exc:
            answer = f"请求失败: {exc}"

        st.session_state.messages.append({"role": "assistant", "content": answer})
        with st.chat_message("assistant"):
            st.markdown(answer)

    st.divider()
    st.subheader("添加记忆")
    st.text_area("背景/经历条目", key="memory_text", height=120)
    st.slider("重要度", 1, 5, key="memory_importance")
    left_col, right_col = st.columns(2)
    write_clicked = left_col.button("写入记忆")
    view_clicked = False
    if st.session_state.show_memory_entry:
        view_clicked = right_col.button("查看当前NPC记忆")

    if write_clicked:
        payload = {
            "npc_id": npc_id,
            "content": st.session_state.memory_text,
            "importance": st.session_state.memory_importance,
        }
        try:
            r = requests.post(f"{backend_url}/npc/memory/add", json=payload, timeout=20)
            r.raise_for_status()
            result = r.json()
            after_memory_write_success(st.session_state, result)
            st.success(f"写入成功: {result.get('doc_id', 'unknown')}")
            if should_refresh_memory_after_write(st.session_state, npc_id):
                refresh_resp = requests.get(
                    f"{backend_url}/npc/memory/list",
                    params={"npc_id": npc_id, "limit": 20},
                    timeout=20,
                )
                refresh_resp.raise_for_status()
                refresh_data = refresh_resp.json()
                st.session_state.memory_items = refresh_data.get("items", [])
                st.session_state.memory_total = int(refresh_data.get("total", 0))
                st.session_state.memory_fetch_error = None
                st.session_state.memory_loaded_npc_id = npc_id
        except requests.RequestException as exc:
            after_memory_write_failure(st.session_state, str(exc))
        except Exception as exc:  # pragma: no cover
            after_memory_write_failure(st.session_state, str(exc))

    if view_clicked:
        try:
            r = requests.get(f"{backend_url}/npc/memory/list", params={"npc_id": npc_id, "limit": 20}, timeout=20)
            r.raise_for_status()
            data = r.json()
            st.session_state.memory_items = data.get("items", [])
            st.session_state.memory_total = int(data.get("total", 0))
            st.session_state.memory_fetch_error = None
            st.session_state.memory_loaded_npc_id = npc_id
        except requests.RequestException as exc:
            st.session_state.memory_fetch_error = str(exc)
            st.session_state.memory_loaded_npc_id = npc_id

    if should_render_memory_panel(st.session_state, npc_id):
        with st.expander(f"当前NPC记忆（{st.session_state.memory_total}）", expanded=False):
            if st.session_state.memory_fetch_error:
                st.error(f"记忆获取失败: {st.session_state.memory_fetch_error}")
            elif not st.session_state.memory_items:
                st.caption("暂无可展示记忆。")
            else:
                for idx, item in enumerate(st.session_state.memory_items, start=1):
                    content = item.get("content", "")
                    ts = item.get("timestamp", "")
                    imp = item.get("importance", 1)
                    doc_id = item.get("doc_id", "")
                    mem_col1, mem_col2 = st.columns([6, 1])
                    mem_col1.markdown(f"{idx}. `[{ts}]` 重要度 `{imp}`: {content}")
                    if doc_id and mem_col2.button("删除", key=f"delete_memory_{npc_id}_{doc_id}"):
                        try:
                            del_resp = requests.post(
                                f"{backend_url}/npc/memory/delete",
                                json={"npc_id": npc_id, "doc_id": doc_id},
                                timeout=20,
                            )
                            del_resp.raise_for_status()
                            del_data = del_resp.json()
                            if del_data.get("status") in {"deleted", "already_deleted"}:
                                refresh_resp = requests.get(
                                    f"{backend_url}/npc/memory/list",
                                    params={"npc_id": npc_id, "limit": 20},
                                    timeout=20,
                                )
                                refresh_resp.raise_for_status()
                                refresh_data = refresh_resp.json()
                                st.session_state.memory_items = refresh_data.get("items", [])
                                st.session_state.memory_total = int(refresh_data.get("total", 0))
                                st.session_state.memory_fetch_error = None
                                st.session_state.memory_loaded_npc_id = npc_id
                                st.success(f"记忆已删除: {doc_id}")
                                st.rerun()
                            else:
                                st.warning(f"删除结果: {del_data.get('status')}")
                        except requests.RequestException as exc:
                            st.error(f"删除记忆失败: {exc}")

    caption_text = build_last_memory_caption(st.session_state.get("last_memory_result"))
    if caption_text:
        st.caption(caption_text)
    if st.session_state.memory_write_error:
        st.error(f"写入失败: {st.session_state.memory_write_error}")

    if st.button("检查后端健康状态"):
        try:
            r = requests.get(f"{backend_url}/health", timeout=10)
            st.json(r.json())
        except requests.RequestException as exc:
            st.error(f"健康检查失败: {exc}")

    st.divider()
    with st.expander("世界观文档管理", expanded=False):
        st.text_input("世界观分组ID", key="world_group_id", placeholder="例如：world_north")
        st.text_area("世界观文本录入", key="world_text_input", height=140, placeholder="可直接输入世界观设定文本")
        text_col1, text_col2 = st.columns(2)
        import_text_clicked = text_col1.button("写入文本到世界观分组")
        export_filename = f"{(st.session_state.world_group_id.strip() or 'group_1')}_world_lore.txt"
        text_col2.download_button(
            "导出当前文本为txt",
            data=st.session_state.world_text_input.encode("utf-8"),
            file_name=export_filename,
            mime="text/plain",
        )
        if import_text_clicked:
            gid = st.session_state.world_group_id.strip()
            text_input = st.session_state.world_text_input.strip()
            if not gid:
                st.error("请先输入世界观分组ID")
            elif not text_input:
                st.error("请先输入世界观文本")
            else:
                try:
                    resp = requests.post(
                        f"{backend_url}/world/doc/import",
                        data={"group_id": gid},
                        files={"file": ("manual_input.txt", text_input.encode("utf-8"), "text/plain")},
                        timeout=60,
                    )
                    resp.raise_for_status()
                    r = resp.json()
                    st.session_state.world_import_results = [
                        {"file": "manual_input.txt", "ok": True, "result": r}
                    ] + st.session_state.world_import_results
                    st.success(f"文本写入成功: doc_id={r.get('doc_id')} chunks={r.get('chunks')}")
                except requests.RequestException as exc:
                    st.error(f"文本写入失败: {exc}")

        uploaded_files = st.file_uploader(
            "导入世界观文档（txt/md/docx，可多选）",
            type=["txt", "md", "docx"],
            accept_multiple_files=True,
        )
        import_world_clicked = st.button("导入世界观文档")
        if import_world_clicked:
            gid = st.session_state.world_group_id.strip()
            if not gid:
                st.error("请先输入世界观分组ID")
            elif not uploaded_files:
                st.error("请至少选择一个文档文件")
            else:
                results = []
                for f in uploaded_files:
                    try:
                        resp = requests.post(
                            f"{backend_url}/world/doc/import",
                            data={"group_id": gid},
                            files={"file": (f.name, f.getvalue(), "application/octet-stream")},
                            timeout=60,
                        )
                        resp.raise_for_status()
                        results.append({"file": f.name, "ok": True, "result": resp.json()})
                    except requests.RequestException as exc:
                        results.append({"file": f.name, "ok": False, "error": str(exc)})
                st.session_state.world_import_results = results

        if st.session_state.world_import_results:
            for item in st.session_state.world_import_results:
                if item["ok"]:
                    r = item["result"]
                    st.success(f"{item['file']} -> doc_id={r.get('doc_id')} chunks={r.get('chunks')}")
                else:
                    st.error(f"{item['file']} 导入失败: {item['error']}")

        list_world_clicked = st.button("查看世界观文档列表")
        if list_world_clicked:
            try:
                gid = st.session_state.world_group_id.strip() or None
                resp = requests.get(f"{backend_url}/world/doc/list", params={"group_id": gid} if gid else None, timeout=20)
                resp.raise_for_status()
                data = resp.json()
                st.session_state.world_docs = data.get("items", [])
                st.session_state.world_docs_loaded = True
                st.session_state.world_docs_error = None
            except requests.HTTPError as exc:
                st.session_state.world_docs_loaded = True
                if is_http_not_found(exc):
                    st.session_state.world_docs = []
                    st.session_state.world_docs_error = None
                else:
                    st.session_state.world_docs_error = str(exc)
            except requests.RequestException as exc:
                st.session_state.world_docs_loaded = True
                st.session_state.world_docs_error = str(exc)

        if st.session_state.world_docs_error:
            st.error(f"世界观文档获取失败: {st.session_state.world_docs_error}")
            _unset_badge("世界观文档")
        elif st.session_state.world_docs:
            for d in st.session_state.world_docs:
                doc_id = d.get("doc_id")
                doc_col1, doc_col2 = st.columns([5, 1])
                doc_col1.markdown(
                    f"- `{doc_id}` | 组 `{d.get('group_id')}` | {d.get('filename')} | {d.get('imported_at')}"
                )
                if doc_col2.button("删除", key=f"delete_world_doc_{doc_id}"):
                    try:
                        del_resp = requests.post(
                            f"{backend_url}/world/doc/delete",
                            json={"doc_id": doc_id},
                            timeout=20,
                        )
                        del_resp.raise_for_status()
                        st.success(f"已删除文档: {doc_id}")
                        st.session_state.world_docs = [
                            item for item in st.session_state.world_docs if item.get("doc_id") != doc_id
                        ]
                    except requests.RequestException as exc:
                        st.error(f"删除文档失败: {exc}")
        elif st.session_state.world_docs_loaded:
            _unset_badge("世界观文档")
        else:
            _unset_badge("世界观文档")

    with st.expander("NPC分组管理", expanded=False):
        st.subheader("NPC分组绑定")
        st.text_input("绑定到世界观分组", key="world_bind_group_id", placeholder="例如：world_north")
        bind_clicked = st.button("绑定当前NPC到该分组")
        if bind_clicked:
            if not npc_id.strip():
                st.error("请先选择或输入一个NPC ID")
            elif not st.session_state.world_bind_group_id.strip():
                st.error("请先输入分组ID")
            else:
                try:
                    resp = requests.post(
                        f"{backend_url}/world/group/bind-npc",
                        json={"npc_id": npc_id.strip(), "group_id": st.session_state.world_bind_group_id.strip()},
                        timeout=20,
                    )
                    resp.raise_for_status()
                    st.session_state.current_npc_groups = resp.json().get("group_ids", [])
                    st.session_state.current_npc_group_loaded = True
                    st.success("NPC分组绑定成功")
                except requests.HTTPError as exc:
                    if is_http_not_found(exc):
                        st.error("后端未启用世界观分组接口，请重启后端后重试。")
                    else:
                        st.error(f"NPC分组绑定失败: {exc}")
                except requests.RequestException as exc:
                    st.error(f"NPC分组绑定失败: {exc}")

        query_group_clicked = st.button("查看当前NPC绑定分组")
        if query_group_clicked and npc_id.strip():
            try:
                resp = requests.get(f"{backend_url}/world/group/get-npc", params={"npc_id": npc_id.strip()}, timeout=20)
                resp.raise_for_status()
                st.session_state.current_npc_groups = resp.json().get("group_ids", [])
                st.session_state.current_npc_group_loaded = True
            except requests.HTTPError as exc:
                if is_http_not_found(exc):
                    st.session_state.current_npc_groups = []
                    st.session_state.current_npc_group_loaded = True
                else:
                    st.error(f"获取绑定分组失败: {exc}")
            except requests.RequestException as exc:
                st.error(f"获取绑定分组失败: {exc}")
        if st.session_state.current_npc_group_loaded:
            group_list = [str(x).strip() for x in st.session_state.current_npc_groups if str(x).strip()]
            if not group_list:
                _unset_badge("当前NPC绑定分组")
            else:
                st.caption(f"当前NPC绑定分组: {', '.join(group_list)}")
                remove_gid = st.selectbox(
                    "从当前NPC解绑某个分组",
                    options=group_list,
                    key="world_unbind_group_id",
                )
                if st.button("解绑所选分组"):
                    try:
                        unbind_resp = requests.post(
                            f"{backend_url}/world/group/unbind-npc",
                            json={"npc_id": npc_id.strip(), "group_id": remove_gid},
                            timeout=20,
                        )
                        unbind_resp.raise_for_status()
                        st.session_state.current_npc_groups = unbind_resp.json().get("group_ids", [])
                        st.success("解绑成功")
                        st.rerun()
                    except requests.RequestException as exc:
                        st.error(f"解绑失败: {exc}")


if __name__ == "__main__":
    main()
