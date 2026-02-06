# ScreenForge PRO

ScreenForge PRO é uma ferramenta de gravação de tela poderosa e moderna desenvolvida em Python.

## 🚀 Funcionalidades

- 🎥 **Gravação de Tela**: Grave sua tela inteira ou selecione uma região específica.
- 🎙️ **Gravação de Áudio**: Suporte para gravação de áudio do sistema e microfone.
- ⚙️ **Configurações Avançadas**: Controle de qualidade, FPS e seleção de monitor.
- 🎨 **Interface Moderna**: Interface gráfica intuitiva construída com CustomTkinter.
- 🔧 **Atalhos**: Atalhos de teclado para iniciar e parar gravações rapidamente.

## 📦 Instalação

1. Clone este repositório:
   ```bash
   git clone https://github.com/seu-usuario/ScreenForge_PRO.git
   cd ScreenForge_PRO
   ```

2. Crie um ambiente virtual (recomendado):
   ```bash
   python -m venv venv
   # No Windows:
   venv\Scripts\activate
   # No Linux/Mac:
   source venv/bin/activate
   ```

3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

## 🛠️ Uso

Para iniciar a aplicação, execute o arquivo principal:

```bash
python main.py
```

### Dependências Principais

- `customtkinter`: Interface gráfica.
- `mss`: Captura de tela rápida.
- `opencv-python`: Processamento de vídeo.
- `sounddevice` & `soundfile`: Gravação de áudio.
- `imageio-ffmpeg`: Codificação de vídeo.

## 📝 Licença

Este projeto está sob a licença [MIT](LICENSE).
