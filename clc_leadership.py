"""
CLC Leadership Document Library
Folders: Site Planning (+ more can be added)
Backed by Supabase Storage + clc_documents table (shared with doc library)
"""

import streamlit as st
from supabase import create_client, Client
from datetime import datetime
import uuid

# ── PAGE CONFIG ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CLC Leadership",
    page_icon="👔",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── STYLING ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
  * { font-family: 'Inter', sans-serif; }
  .stApp { background: #f8fafc; }

  .stButton>button {
    background: #1e293b !important; color: white !important;
    border: none !important; border-radius: 6px !important;
    padding: 0.45rem 1.1rem !important; font-weight: 600 !important;
    transition: all 0.15s !important;
  }
  .stButton>button:hover { background: #0f172a !important; }
  button[kind="primary"] { background: #2563eb !important; }
  button[kind="primary"]:hover { background: #1d4ed8 !important; }

  .doc-card {
    background: white;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 1rem 1.25rem;
    margin-bottom: 0.6rem;
    display: flex;
    align-items: center;
    gap: 1rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  }
  .doc-icon { font-size: 1.6rem; flex-shrink: 0; }
  .doc-info { flex: 1; min-width: 0; }
  .doc-title { font-weight: 600; font-size: 0.95rem; color: #0f172a; }
  .doc-meta  { font-size: 0.78rem; color: #64748b; margin-top: 2px; }

  .folder-header {
    background: linear-gradient(135deg, #1e293b, #334155);
    color: white;
    border-radius: 10px;
    padding: 0.85rem 1.25rem;
    margin-bottom: 1rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
  }
  .folder-header h3 { margin: 0; font-size: 1rem; font-weight: 700; }
  .folder-header p  { margin: 0.15rem 0 0; font-size: 0.8rem; opacity: 0.7; }
</style>
""", unsafe_allow_html=True)

# ── SUPABASE ───────────────────────────────────────────────────────────────────
@st.cache_resource
def init_supabase() -> Client | None:
    try:
        url = st.secrets["supabase"]["url"]
        key = st.secrets["supabase"]["key"]
        return create_client(url, key)
    except Exception as e:
        st.warning(f"Supabase not connected: {e}")
        return None

supabase: Client | None = init_supabase()
BUCKET = "clc-documents"

# ── FOLDERS ────────────────────────────────────────────────────────────────────
# To add a new folder, just add an entry here — no other code changes needed
FOLDERS = {
    "leadership_site_planning": {
        "label": "Site Planning",
        "icon":  "🗂️",
        "desc":  "Site plans, strategic documents and planning resources",
    },
    # Example — uncomment to add more folders:
    # "leadership_staffing": {
    #     "label": "Staffing",
    #     "icon":  "👥",
    #     "desc":  "Staffing documents, position descriptions and rosters",
    # },
    # "leadership_finance": {
    #     "label": "Finance",
    #     "icon":  "💰",
    #     "desc":  "Budget documents and financial planning",
    # },
}

# ── HELPERS ────────────────────────────────────────────────────────────────────
def load_docs(folder_key: str) -> list:
    if not supabase:
        return st.session_state.get(f"local_docs_{folder_key}", [])
    try:
        resp = (
            supabase.table("clc_documents")
            .select("*")
            .eq("section", folder_key)
            .order("uploaded_at", desc=True)
            .execute()
        )
        return resp.data or []
    except Exception as e:
        st.error(f"Could not load documents: {e}")
        return []


def save_doc_record(folder_key, title, filename, storage_path, uploaded_by, file_size) -> bool:
    record = {
        "id":           str(uuid.uuid4()),
        "section":      folder_key,
        "title":        title.strip(),
        "filename":     filename,
        "storage_path": storage_path,
        "uploaded_by":  uploaded_by,
        "uploaded_at":  datetime.now().isoformat(),
        "file_size_kb": round(file_size / 1024, 1),
    }
    if supabase:
        try:
            supabase.table("clc_documents").insert(record).execute()
            return True
        except Exception as e:
            st.error(f"Could not save record: {e}")
            return False
    else:
        key = f"local_docs_{folder_key}"
        if key not in st.session_state:
            st.session_state[key] = []
        st.session_state[key].insert(0, record)
        return True


def delete_doc(doc: dict) -> bool:
    if supabase:
        try:
            supabase.storage.from_(BUCKET).remove([doc["storage_path"]])
            supabase.table("clc_documents").delete().eq("id", doc["id"]).execute()
            return True
        except Exception as e:
            st.error(f"Delete failed: {e}")
            return False
    return False


def get_download_url(storage_path: str) -> str | None:
    if not supabase:
        return None
    try:
        resp = supabase.storage.from_(BUCKET).create_signed_url(storage_path, 3600)
        return resp.get("signedURL") or resp.get("signed_url")
    except Exception:
        return None


def check_viewer() -> bool:
    return st.session_state.get("is_viewer", False)

def check_admin() -> bool:
    return st.session_state.get("is_admin", False)

def render_login_wall():
    """Full-page login — leadership access only."""
    st.markdown("""
    <div style="max-width:420px;margin:4rem auto;">
    <div style="background:linear-gradient(135deg,#0f172a,#1e3a5f);color:white;
                border-radius:12px;padding:1.5rem;text-align:center;margin-bottom:1.5rem;">
      <div style="font-size:2.5rem;">👔</div>
      <h2 style="margin:0.5rem 0 0;font-size:1.3rem;font-weight:700;">CLC Leadership</h2>
      <p style="margin:0.4rem 0 0;opacity:0.7;font-size:0.85rem;">
        Cowandilla Learning Centre
      </p>
    </div>
    </div>
    """, unsafe_allow_html=True)

    col_l, col_m, col_r = st.columns([1, 2, 1])
    with col_m:
        pwd = st.text_input("Enter access password", type="password", key="login_wall_pwd")
        if st.button("🔓 Enter", key="login_wall_btn", type="primary", use_container_width=True):
            try:
                admin_pass = st.secrets.get("admin_password", "CLC2026admin")
            except Exception:
                admin_pass = "CLC2026admin"
            if pwd == admin_pass:
                st.session_state.is_viewer = True
                st.session_state.is_admin  = True
                st.rerun()
            else:
                st.error("🚫 This area is for CLC Leadership only. If you have arrived here in error, please return to the staff portal.")


# ── MAIN ───────────────────────────────────────────────────────────────────────
def main():
    if not check_viewer():
        render_login_wall()
        return

    # Header
    st.markdown("""
    <div style="background:linear-gradient(135deg,#0f172a,#1e3a5f);
                color:white;border-radius:12px;padding:1.25rem 1.5rem;
                margin-bottom:1.5rem;">
      <h1 style="margin:0;font-size:1.4rem;font-weight:700;">👔 CLC Leadership</h1>
      <p style="margin:0.3rem 0 0;opacity:0.7;font-size:0.85rem;">
        Leadership documents and resources — Cowandilla Learning Centre
      </p>
    </div>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.markdown("### ⚙️ Session")
        st.success("✅ Leadership access")
        if st.button("🚪 Logout", key="sidebar_logout"):
            st.session_state.is_viewer = False
            st.session_state.is_admin  = False
            st.rerun()
        st.markdown("---")
        st.caption("CLC Leadership · Cowandilla Learning Centre")

    st.markdown("")

    for folder_key, folder_cfg in FOLDERS.items():
        render_folder(folder_key, folder_cfg)


if __name__ == "__main__":
    main()
def render_folder(folder_key: str, folder_cfg: dict):
    docs = load_docs(folder_key)

    st.markdown(f"""
    <div class="folder-header">
      <span style="font-size:1.5rem;">{folder_cfg['icon']}</span>
      <div>
        <h3>{folder_cfg['label']}</h3>
        <p>{folder_cfg['desc']}</p>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Upload area (admin only)
    if check_admin():
        with st.expander("➕ Upload to this folder", expanded=True):
            doc_title = st.text_input(
                "Document Title *",
                placeholder="e.g. 2026 Site Plan Draft",
                key=f"title_{folder_key}"
            )
            uploaded_file = st.file_uploader(
                "Choose file",
                type=["pdf", "docx", "doc", "xlsx", "xls", "pptx", "ppt", "png", "jpg", "jpeg", "txt"],
                key=f"upload_{folder_key}",
                help="Accepted: PDF, Word, Excel, PowerPoint, images, text"
            )
            uploader_name = st.text_input(
                "Your name",
                placeholder="e.g. Candice Cooper",
                key=f"uploader_{folder_key}"
            )
            if st.button("📤 Upload Document", key=f"upload_btn_{folder_key}", type="primary"):
                if not doc_title:
                    st.warning("Please enter a document title.")
                elif not uploaded_file:
                    st.warning("Please select a file.")
                else:
                    safe_name    = uploaded_file.name.replace(" ", "_")
                    storage_path = f"{folder_key}/{uuid.uuid4().hex[:8]}_{safe_name}"
                    file_bytes   = uploaded_file.read()
                    upload_ok    = True
                    if supabase:
                        try:
                            supabase.storage.from_(BUCKET).upload(
                                storage_path, file_bytes,
                                {"content-type": uploaded_file.type or "application/octet-stream"}
                            )
                        except Exception as e:
                            st.error(f"Storage upload failed: {e}")
                            upload_ok = False
                    if upload_ok:
                        saved = save_doc_record(
                            folder_key, doc_title, uploaded_file.name,
                            storage_path, uploader_name or "Admin", len(file_bytes)
                        )
                        if saved:
                            st.success(f"✅ '{doc_title}' uploaded!")
                            st.rerun()

    # Document list
    if not docs:
        st.info("No documents in this folder yet." + (" Upload one above." if check_admin() else ""))
    else:
        st.markdown(f"**{len(docs)} document{'s' if len(docs) != 1 else ''}**")
        for doc in docs:
            ext  = doc.get("filename", "").rsplit(".", 1)[-1].lower()
            icon = {
                "pdf": "📕", "docx": "📝", "doc": "📝",
                "xlsx": "📊", "xls": "📊", "pptx": "📊", "ppt": "📊",
                "png": "🖼️", "jpg": "🖼️", "jpeg": "🖼️", "txt": "📄"
            }.get(ext, "📄")
            try:
                ts = datetime.fromisoformat(doc["uploaded_at"]).strftime("%d %b %Y")
            except Exception:
                ts = doc.get("uploaded_at", "")[:10]
            by_str   = f"Uploaded by {doc['uploaded_by']} · " if doc.get("uploaded_by") else ""
            size_str = f"{doc.get('file_size_kb','?')} KB" if doc.get("file_size_kb") else ""

            col_info, col_btn = st.columns([5, 2])
            with col_info:
                st.markdown(f"""
                <div class="doc-card">
                  <div class="doc-icon">{icon}</div>
                  <div class="doc-info">
                    <div class="doc-title">{doc['title']}</div>
                    <div class="doc-meta">{by_str}{ts}{' · ' + size_str if size_str else ''}</div>
                  </div>
                </div>
                """, unsafe_allow_html=True)
            with col_btn:
                st.write("")
                url = get_download_url(doc.get("storage_path", ""))
                if url:
                    st.link_button("⬇ Download", url, use_container_width=True)
                else:
                    st.caption("No download link")
                if check_admin():
                    if st.button("🗑️ Delete", key=f"del_{doc['id']}", use_container_width=True):
                        st.session_state[f"confirm_del_{doc['id']}"] = True
                        st.rerun()
                    if st.session_state.get(f"confirm_del_{doc['id']}"):
                        st.warning(f"Delete '{doc['title']}'?")
                        cy, cn = st.columns(2)
                        with cy:
                            if st.button("Yes", key=f"yes_del_{doc['id']}", type="primary"):
                                if delete_doc(doc):
                                    st.session_state[f"confirm_del_{doc['id']}"] = False
                                    st.success("Deleted")
                                    st.rerun()
                        with cn:
                            if st.button("No", key=f"no_del_{doc['id']}"):
                                st.session_state[f"confirm_del_{doc['id']}"] = False
                                st.rerun()

    st.markdown("---")


# ── LOGIN / AUTH ───────────────────────────────────────────────────────────────
