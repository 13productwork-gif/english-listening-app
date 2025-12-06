import streamlit as st
import google.generativeai as genai
import json
import asyncio
import edge_tts
import base64

# --- 設定エリア ---
GOOGLE_API_KEY = "AIzaSyCn_9P1Leg6S5K8WHWJvoQjZSkYc-3hbwc" # ★ここにAPIキーを入れてください
genai.configure(api_key=GOOGLE_API_KEY)

model = genai.GenerativeModel('gemini-2.5-flash', generation_config={"response_mime_type": "application/json"})

# --- 言語とボイスの設定 ---
VOICE_MAP = {
    # 英語圏
    "🇺🇸 英語 (米 - 女性)": ("en-US-AriaNeural", "English"),
    "🇺🇸 英語 (米 - 男性)": ("en-US-ChristopherNeural", "English"),
    "🇬🇧 英語 (英 - 女性)": ("en-GB-SoniaNeural", "English"),
    "🇬🇧 英語 (英 - 男性)": ("en-GB-RyanNeural", "English"),
    "🇦🇺 英語 (豪 - 女性)": ("en-AU-NatashaNeural", "English"),
    "🇦🇺 英語 (豪 - 男性)": ("en-AU-WilliamNeural", "English"),
    
    # アジア
    "🇨🇳 中国語 (女性)": ("zh-CN-XiaoxiaoNeural", "Simplified Chinese"),
    "🇨🇳 中国語 (男性)": ("zh-CN-YunxiNeural", "Simplified Chinese"),
    "🇰🇷 韓国語 (女性)": ("ko-KR-SunHiNeural", "Korean"),
    "🇰🇷 韓国語 (男性)": ("ko-KR-InJoonNeural", "Korean"),
    
    # ヨーロッパ
    "🇫🇷 フランス語 (女性)": ("fr-FR-DeniseNeural", "French"),
    "🇫🇷 フランス語 (男性)": ("fr-FR-HenriNeural", "French"),
    "🇪🇸 スペイン語 (女性)": ("es-ES-ElviraNeural", "Spanish"),
    "🇪🇸 スペイン語 (男性)": ("es-ES-AlvaroNeural", "Spanish"),
    "🇩🇪 ドイツ語 (女性)": ("de-DE-KatjaNeural", "German"),
    "🇩🇪 ドイツ語 (男性)": ("de-DE-ConradNeural", "German"),
    "🇮🇹 イタリア語 (女性)": ("it-IT-ElsaNeural", "Italian"),
    "🇮🇹 イタリア語 (男性)": ("it-IT-DiegoNeural", "Italian"),
    "🇷🇺 ロシア語 (女性)": ("ru-RU-SvetlanaNeural", "Russian"),
    "🇷🇺 ロシア語 (男性)": ("ru-RU-DmitryNeural", "Russian"),
}

# レベル設定
LEVEL_LIST = [
    "初級 (Beginner / A1-A2)",
    "中級 (Intermediate / B1-B2)",
    "上級 (Advanced / C1-C2)",
    "ビジネス (Business)",
    "子供向け (Kids)"
]

# --- 音声生成関数 ---
async def generate_audio_edge(text, voice, rate_str, output_file):
    communicate = edge_tts.Communicate(text, voice, rate=rate_str)
    await communicate.save(output_file)

# --- アプリ画面 ---
st.title("🌍 AI多言語リスニング Ver 10.0")
st.write("ロシア語を追加しました！")

# セッションステート初期化
if 'generated_text' not in st.session_state:
    st.session_state['generated_text'] = None
if 'generated_vocab' not in st.session_state:
    st.session_state['generated_vocab'] = None
if 'audio_bytes' not in st.session_state:
    st.session_state['audio_bytes'] = None

# 入力エリア
user_text = st.text_area("学習したい内容（日本語でOK）:", height=150, placeholder="例: モスクワの天気、ロシア料理の注文方法、自己紹介など")

col1, col2, col3 = st.columns(3)
with col1:
    selected_voice_label = st.selectbox("言語・声を選択", list(VOICE_MAP.keys()))
with col2:
    level = st.selectbox("レベル", LEVEL_LIST, index=1)
with col3:
    speed_val = st.slider("読み上げ速度", 0.5, 2.0, 1.0, 0.1)

target_voice_id, target_language_name = VOICE_MAP[selected_voice_label]

if st.button("作成開始"):
    if not user_text:
        st.warning("テキストを入力してください。")
    else:
        st.info(f"AIが {target_language_name} のテキストを作成中...")
        try:
            prompt = f"""
            Task: Write a natural text in {target_language_name} based on the input topic.
            Input Topic: {user_text}
            Difficulty Level: {level}
            Output JSON format:
            {{
                "target_text": "The text in {target_language_name}",
                "vocabulary": [
                    {{"word": "Word in {target_language_name}", "meaning": "Meaning in Japanese"}}
                ]
            }}
            """
            response = model.generate_content(prompt)
            data = json.loads(response.text)
            
            st.session_state['generated_text'] = data.get("target_text", "")
            st.session_state['generated_vocab'] = data.get("vocabulary", [])

            if not st.session_state['generated_text']:
                st.error("テキスト生成に失敗しました。")
                st.stop()

            st.info(f"音声を生成中... ({target_language_name})")
            rate_percent = int((speed_val - 1.0) * 100)
            rate_str = f"{rate_percent:+d}%"
            output_filename = "multilingual_audio_v10.mp3"

            asyncio.run(generate_audio_edge(st.session_state['generated_text'], target_voice_id, rate_str, output_filename))

            with open(output_filename, "rb") as f:
                st.session_state['audio_bytes'] = f.read()
            st.success("完了しました！")

        except Exception as e:
            st.error(f"エラーが発生しました: {e}")

# 結果表示
if st.session_state['generated_text']:
    st.markdown("---")
    st.subheader(f"📄 生成されたテキスト ({target_language_name})")
    st.write(st.session_state['generated_text'])

    if st.session_state['audio_bytes']:
        st.subheader("▶️ 音声再生")
        b64 = base64.b64encode(st.session_state['audio_bytes']).decode()
        md = f"""
            <audio controls style="width: 100%;">
            <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
            </audio>
            """
        st.markdown(md, unsafe_allow_html=True)
        st.download_button(label="📥 音声ファイルをダウンロード", data=st.session_state['audio_bytes'], file_name="multilingual_audio.mp3", mime="audio/mp3")

    st.subheader("📚 重要単語リスト")
    st.table(st.session_state['generated_vocab'])
