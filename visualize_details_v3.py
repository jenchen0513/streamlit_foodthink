import streamlit as st
import pandas as pd

st.set_page_config(page_title="CSV Mini DB", layout="wide")

st.title("📚 CSV → Mini Database Viewer")

# --- File upload ---
uploaded_file = st.file_uploader("Upload your CSV file", type=["csv"])
if uploaded_file is None:
    st.info("👆 Upload a CSV file to begin.")
    st.stop()

# --- Load data ---
try:
    df = pd.read_csv(uploaded_file, low_memory=False)
except UnicodeDecodeError:
    df = pd.read_csv(uploaded_file, encoding="utf-8", low_memory=False)

# --- Detect important columns ---
cols = {c.lower(): c for c in df.columns}

def find_col(possible_names):
    for n in possible_names:
        for low, orig in cols.items():
            if n.lower() in low:
                return orig
    return None

col_abstract = find_col(["abstract note", "abstract"])
col_chinese = find_col(["中文摘要（机翻）", "中文摘要", "chinese abstract"])
col_title_cn = find_col(["中文标题", "chinese title", "标题"])
col_sheet = find_col(["sheet", "类别", "category"])

if col_abstract is None and col_chinese is None:
    st.warning("Could not find the long-text columns automatically.")
    st.write("Columns detected:", list(df.columns))
    st.stop()

# --- Determine ID/title columns ---
id_column = None
for c in ["id", "index"]:
    if c in df.columns:
        id_column = c
        break
if id_column is None:
    df = df.reset_index().rename(columns={"index": "id"})
    id_column = "id"

# Use Chinese title if available, otherwise fallback
title_column = col_title_cn or find_col(["title", "name", "Title"]) or id_column

# --- Filter by 'sheet' if available ---
if col_sheet:
    unique_sheets = sorted(df[col_sheet].dropna().unique())
    selected_sheet = st.selectbox("🗂 Select sheet/category", ["All"] + list(unique_sheets))
    if selected_sheet != "All":
        df = df[df[col_sheet] == selected_sheet]

# --- Search ---
search_query = st.text_input("🔍 Search titles or text:")
if search_query:
    mask = df.apply(lambda row: row.astype(str).str.contains(search_query, case=False, na=False)).any(axis=1)
    df = df[mask]

# --- Show table with clickable titles ---
st.subheader("Table View")

if df.empty:
    st.warning("No data matches your selection or search.")
    st.stop()

for _, row in df.head(500).iterrows():
    label = str(row[title_column]) if pd.notna(row[title_column]) else f"Row {row[id_column]}"
    if st.button(label, key=f"btn_{row[id_column]}"):
        st.session_state["selected_id"] = row[id_column]

# --- Detail view ---
selected_id = st.session_state.get("selected_id")

if selected_id is not None:
    st.markdown("---")
    st.subheader("Detail View")

    row = df[df[id_column] == selected_id]
    if not row.empty:
        r = row.iloc[0]

        st.markdown(f"**ID:** {r[id_column]}")

        compact = r.drop(labels=[col_abstract, col_chinese], errors='ignore').to_frame().reset_index()
        compact.columns = ["Field", "Value"]
        st.dataframe(compact, use_container_width=True, hide_index=True)

        if col_abstract:
            st.markdown("### Abstract")
            st.write(r.get(col_abstract, "(empty)"))

        if col_chinese:
            st.markdown("### 中文摘要（机翻）")
            st.write(r.get(col_chinese, "(empty)"))

        if st.button("⬅️ Back to Table"):
            st.session_state["selected_id"] = None
            st.experimental_rerun()
