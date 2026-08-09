import streamlit as st
import streamlit.components.v1 as components
import subprocess
import tempfile
import os

st.set_page_config(page_title="实时视频录制消音器", page_icon="📹", layout="centered")

st.title("📹 实时录像与自动消音工具")
st.write("直接在下方相机预览窗口录制动态视频，录制结束后自动导出无声版本。")

# 自定义前端录像组件 (HTML5 MediaRecorder API)
recorder_html = """
<div style="text-align: center; font-family: sans-serif;">
    <video id="preview" autoplay muted playsinline style="width: 100%; max-width: 500px; border-radius: 8px; background: #000; display: block; margin: 0 auto;"></video>
    <div style="margin-top: 15px;">
        <button id="startBtn" style="background: #ff4b4b; color: white; border: none; padding: 10px 20px; border-radius: 6px; font-size: 16px; cursor: pointer; margin-right: 10px;">🔴 开始录制</button>
        <button id="stopBtn" disabled style="background: #555; color: white; border: none; padding: 10px 20px; border-radius: 6px; font-size: 16px; cursor: pointer;">⏹️ 停止录制</button>
    </div>
    <p id="status" style="margin-top: 10px; color: #888; font-size: 14px;">准备就绪，请允许摄像头和麦克风权限</p>
</div>

<script>
let mediaRecorder;
let recordedChunks = [];

const preview = document.getElementById('preview');
const startBtn = document.getElementById('startBtn');
const stopBtn = document.getElementById('stopBtn');
const status = document.getElementById('status');

// 初始化摄像头画面
navigator.mediaDevices.getUserMedia({ video: true, audio: true })
    .then(stream => {
        preview.srcObject = stream;
        
        startBtn.onclick = () => {
            recordedChunks = [];
            mediaRecorder = new MediaRecorder(stream, { mimeType: 'video/webm' });
            
            mediaRecorder.ondataavailable = event => {
                if (event.data.size > 0) recordedChunks.push(event.data);
            };
            
            mediaRecorder.onstop = () => {
                const blob = new Blob(recordedChunks, { type: 'video/webm' });
                const reader = new FileReader();
                reader.readAsDataURL(blob);
                reader.onloadend = () => {
                    const base64data = reader.result;
                    // 通过 Streamlit 的自定义事件传回 base64 视频数据
                    window.parent.postMessage({
                        type: "streamlit:setComponentValue",
                        value: base64data
                    }, "*");
                };
                status.innerText = "录制完成！正在传送数据...";
            };

            mediaRecorder.start();
            startBtn.disabled = true;
            stopBtn.disabled = false;
            stopBtn.style.background = "#0070f3";
            status.innerText = "🔴 正在录制中...";
        };

        stopBtn.onclick = () => {
            mediaRecorder.stop();
            startBtn.disabled = false;
            stopBtn.disabled = true;
            stopBtn.style.background = "#555";
        };
    })
    .catch(err => {
        status.innerText = "❌ 摄像头获取失败：" + err.message;
    });
</script>
"""

# 在 Streamlit 中渲染录像组件
video_data = components.html(recorder_html, height=400)

# 当用户停止录像并传送回 Base64 数据后，后端触发 FFmpeg 自动消音
if video_data is not None:
    st.divider()
    st.subheader("⚙️ 正在自动处理视频...")
    
    import base64
    # 解码前端发过来的 base64 视频流
    header, encoded = video_data.split(",", 1)
    raw_bytes = base64.b64decode(encoded)

    with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp_in:
        tmp_in.write(raw_bytes)
        input_path = tmp_in.name

    output_path = tempfile.mktemp(suffix='.mp4')

    try:
        with st.spinner("正在剥离声音 track..."):
            # FFmpeg 移除音频 track (-an) 并封装成 mp4
            cmd = [
                "ffmpeg", "-y",
                "-i", input_path,
                "-c:v", "copy",
                "-an",
                output_path
            ]
            
            subprocess.run(cmd, check=True)

            with open(output_path, "rb") as f:
                silent_bytes = f.read()

            st.success("🎉 静音视频处理完成！")
            st.video(silent_bytes)

            st.download_button(
                label="⬇️ 下载无声视频 (MP4)",
                data=silent_bytes,
                file_name="silent_recording.mp4",
                mime="video/mp4"
            )

    except Exception as e:
        st.error(f"消音失败: {e}")
    finally:
        if os.path.exists(input_path): os.remove(input_path)
        if os.path.exists(output_path): os.remove(output_path)
