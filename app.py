"""Optional Streamlit dashboard. Run: streamlit run app.py --server.address 127.0.0.1"""
from pathlib import Path
import tempfile
import zipfile
import io
import streamlit as st
from clipforge.core import process

st.set_page_config(page_title="ClipForge Local",page_icon="🎬",layout="wide")
st.title("🎬 ClipForge Local")
st.caption("LONG VIDEO → VERTICAL SHORTS  •  Local-first  •  No account required")
with st.sidebar:
    st.header("Export studio")
    count=st.slider("Maximum clips",1,10,3)
    length=st.slider("Seconds per clip",5,120,30)
    mode=st.selectbox("Framing",["blur","crop"],format_func=lambda x:"Blurred background (safe framing)" if x=="blur" else "Center crop (full screen)")
    size=st.selectbox("Resolution",[1080,720,540],format_func=lambda x:f"{x} × {x*16//9}")
    ai=st.checkbox("AI speech analysis + captions (optional Whisper)")
    model=st.selectbox("Local speech model",["tiny","base","small"],index=1,disabled=not ai)
    st.info("AI mode requires faster-whisper and downloads model weights on first use. No paid API is needed.")
video=st.file_uploader("Select your own video",type=["mp4","mov","mkv","webm"],help="Processed on the machine running this app. Run locally for private files.")
if video:
    st.video(video)
    if st.button("⚡ Generate Shorts",type="primary"):
        status=st.empty()
        try:
            with tempfile.TemporaryDirectory(prefix="clipforge-") as tmp:
                root=Path(tmp)
                src=root/("input"+Path(video.name).suffix.lower())
                src.write_bytes(video.getbuffer())
                out=root/"exports"
                results=process(src,out,count=count,length=length,mode=mode,size=size,ai=ai,model=model,progress=status.info)
                data=[]
                for item in results:
                    data.append((item,(out/item["file"]).read_bytes(),(out/item["subtitles"]).read_bytes() if "subtitles" in item else None))
                archive=io.BytesIO()
                with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
                    for f in out.iterdir(): z.write(f,f.name)
                st.session_state["result"]=(video.name,data,archive.getvalue())
            status.success("Export complete!")
        except Exception as err:
            status.error(str(err))
if "result" in st.session_state:
    name,data,archive=st.session_state["result"]
    st.subheader(f"Exports · {name}")
    st.download_button("Download all clips + manifest",archive,"clipforge-exports.zip","application/zip")
    for i,(item,mp4,srt) in enumerate(data):
        left,right=st.columns([1,2])
        with left: st.video(mp4)
        with right:
            st.markdown(f"### Short {i+1}")
            st.write(f"{item['start']:.1f}s → {item['end']:.1f}s · score {item['score']:.2f}")
            st.caption(item["reason"]+" (heuristic, not a virality prediction)")
            st.download_button("MP4",mp4,item["file"],"video/mp4",key=f"mp4{i}")
            if srt: st.download_button("SRT",srt,item["subtitles"],"text/plain",key=f"srt{i}")
else:
    st.markdown("#### How it works\n1. Import a video you own.\n2. Choose clip length, framing and optional AI captions.\n3. Preview and download the vertical videos.")
