import shutil
import urllib.error
import urllib.request

from backend.core.config import settings


def main():
    print("=== Verificación de entorno IA Local (Ollama + llmfit) ===")
    llmfit_bin = shutil.which("llmfit")
    if llmfit_bin:
        print(f"[OK] llmfit detectado en: {llmfit_bin}")
        print("     Sugerencia: ejecuta 'llmfit' para elegir la cuantización óptima para tu GPU/RAM.")
    else:
        print("[INFO] llmfit no está instalado en PATH (opcional para recomendar modelos locales).")

    try:
        with urllib.request.urlopen(f"{settings.ollama_base_url}/api/tags", timeout=2) as resp:
            if resp.status == 200:
                print(f"[OK] Ollama responde en {settings.ollama_base_url}")
                print(f"     Modelo configurado en .env: {settings.ollama_model}")
    except (urllib.error.URLError, TimeoutError, OSError):
        print(f"[INFO] Ollama no responde en {settings.ollama_base_url}.")
        print("       La aplicación funcionará igualmente en modo determinista puro.")


if __name__ == "__main__":
    main()
