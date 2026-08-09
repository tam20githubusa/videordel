import streamlit as st
import streamlit.components.v1 as components
import subprocess
import tempfile
import os
import base64

st.set_page_config(page_title="实时视频录制消音器", page_icon="📹", layout="centered")

st.title("📹 实时录像与自动消音工具")
st.write("点击下方按钮允许相机权限，录制结束后自动导出静音 MP4。")

# 自定义双向通信 HTML5 录像组件
recorder_code = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { margin: 0; font-family: sans-serif; text-align: center; }
        video { width: 100%; max-width: 500px; border-radius: 8px; background: #000; }
        .btn-group { margin-top: 10px; }
        button { padding: 10px 20px; border-radius: 6px; border: none; font-size: 15px; cursor: pointer; color: white; }
        #startBtn { background: #ff4b4b; margin-right: 10px; }
        #stopBtn { background: #555; }
        #status { margin-top: 8px; font-size: 13px; color: #666; }
    </style>
</head>
<body>
    <video id="preview" autoplay muted playsinline></video>
    <div class="btn-group">
        <button id="startBtn">🔴 开始录制</button>
        <button id="stopBtn" disabled>⏹️ 停止录制</button>
    </div>
    <div id="status">准备就绪，请授予摄像头权限</div>

    <script>
        // 初始化与 Streamlit 的通信桥梁
        function sendToStreamlit(value) {
            window.parent.postMessage({
                isStreamlitMessage: true,
                type: "streamlit:setComponentValue",
                value: value
            }, "*");
        }

        let mediaRecorder;
        let recordedChunks = [];
        const preview = document.getElementById('preview');
        const startBtn = document.getElementById('startBtn');
        const stopBtn = document.getElementById('stopBtn');
        const status = document.getElementById('status');

        navigator.mediaDevices.getUserMedia({ video: true, audio: true })
            .then(stream => {
                preview.srcObject = stream;
                status.innerText = "相机已就绪，点击开始录制";

                startBtn.onclick = () => {
                    recordedChunks = [];
                    mediaRecorder = new MediaRecorder(stream, { mimeType: 'video/webm' });
                    
                    mediaRecorder.ondataavailable = e => {
                        if (e.data.size > 0) recordedChunks.push(e.data);
                    };

                    mediaRecorder.onstop = () => {
                        const blob = new Blob(recordedChunks, { type: 'video/webm' });
                        const reader = new FileReader();
                        reader.readAsDataURL(blob);
                        reader.onloadend = () => {
                            status.innerText = "录制完成！正在传送至服务器处理...";
                            sendToStreamlit(reader.result); // 传回 Base64
                        };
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
                status.innerText = "❌ 无法获取摄像头: " + err.message;
            });
    </script>
</body>
</html>
"""

# 使用 html 模式，但通过正确的 value 事件进行接收
# 借助一个简单的 iframe 消息监听组件处理数据传递
video_base64 = st.text_input("隐式数据传输", key="rec_data", label_visibility="collapsed")

# 引入能够接收自定义事件的组件
components.html(recorder_code + """
<script>
    // 监听子 iframe 的消息并转发给 Streamlit 内部输入框
    window.addEventListener("message", (e) => {
        if (e.data && e.data.type === "streamlit:setComponentValue") {
            const inputs = window.parent.document.querySelectorAll('input[type="text"]');
            if (inputs.length > 0) {
                // 找到隐藏输入框并触发 Streamlit 变量更新
                let nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
                nativeInputValueSetter.call(inputs[0], e.data.value);
                inputs[0].dispatchEvent(new Event('input', { bubbles: true }));
            }
        }
    });
</script>
""", height=420)

# 处理逻辑
if video_base64 and "," in video_base64:
    st.divider()
    st.subheader("⚙️ 正在剥离声音...")
    
    try:
        header, encoded = video_base64.split(",", 1)
        raw_bytes = base64.b64decode(encoded)

        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp_in:
            tmp_in.write(raw_bytes)
            input_path = tmp_in.name

        output_path = tempfile.mktemp(suffix='.mp4')

        with st.spinner("FFmpeg 处理中..."):
            cmd = ["ffmpeg", "-y", "-i", input_path, "-c:v", "copy", "-an", output_path]
            subprocess.run(cmd, check=True)

            with open(output_path, "rb") as f:
                silent_bytes = f.read()

            st.success("🎉 静音视频合成成功！")
            st.video(silent_bytes)

            st.download_button(
                label="⬇️ 下载无声 MP4 视频",
                data=silent_bytes,
                file_name="silent_record.mp4",
                mime="video/mp4"
            )

    except Exception as e:
        st.error(f"处理失败: {e}")
    finally:
        if 'input_path' in locals() and os.path.exists(input_path): os.remove(input_path)
        if 'output_path' in locals() and os.path.exists(output_path): os.remove(output_path)
