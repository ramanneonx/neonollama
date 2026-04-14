# NeonOllama 🧠⚡
**Sentient Intelligence System powered by Ollama & Google Gemini**

NeonOllama is a sophisticated desktop companion and orchestration engine designed to transform your PC into a proactive synthetic environment. It combines real-time perception (OCR, vision) with powerful LLM reasoning to automate tasks and interact with the user via voice and a native UI.

## 🚀 Key Features
- **Multi-Model Support**: Defaults to local execution via **Ollama** (Gemma 3, Qwen) with seamless fallback to **Google Gemini** or **Groq**.
- **Real-time Perception**: Screen watcher with OCR and LLava-based vision analysis to understand what you are doing.
- **Voice Interface**: Wake-word activation ("Hey Neon") with Edge-TTS and Whisper-based STT.
- **Workflow Learner**: Learns your habits and automates repetitive tasks.
- **System Integration**: Native control over windows, browser, files, and system settings.
- **Premium UI**: Sleek, glassmorphic desktop interface built for modern aesthetics.

## 🛠️ Installation
1. Install [Ollama](https://ollama.com/) and pull your preferred model (e.g., `ollama pull gemma3:4b`).
2. Clone this repository:
   ```bash
   git clone https://github.com/ramanneonx/neonollama.git
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure your API keys in `config.yaml` (optional).
5. Run the assistant:
   ```bash
   python main.py
   ```

## 📦 Project Structure
- `core/`: Brain and orchestration logic.
- `perception/`: OCR, screen watching, and vision engines.
- `modes/`: Different operation states (API, Ollama, System).
- `frontend/`: Web-based and native UI components.
- `system_tasks/`: Automation scripts for OS interaction.

## 🛡️ License
MIT License - Proprietary assets reserved by RamanNeon.
