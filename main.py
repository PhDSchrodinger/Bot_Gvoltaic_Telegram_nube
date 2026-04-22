from flask import Flask, request
import json
import os
import requests
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
Telegram_token = os.getenv("TELEGRAM_TOKEN")
#print("Telegram:", Telegram_token[:2] if Telegram_token else "NO CARGADO")

openai_key = os.getenv("OPENAI_API_KEY")
#print("OpenAI:", openai_key[:2] if openai_key else "NO CARGADO")

print("Telegram:", "CARGADO ✅" if Telegram_token else "NO CARGADO ❌")
print("OpenAI:", "CARGADO ✅" if openai_key else "NO CARGADO ❌")



app = Flask(__name__)

# ── Variables de entorno ──────────────────────────────────────
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
#OPENAI_API_KEY = "sk-proj..."

if not TELEGRAM_TOKEN:
    raise ValueError("Falta TELEGRAM_TOKEN en las variables de entorno.")
if not OPENAI_API_KEY:
    raise ValueError("Falta OPENAI_API_KEY en las variables de entorno.")   

TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"

# ── Cliente OpenAI ────────────────────────────────────────────
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# ── Tu System Prompt ──────────────────────────────────────────
SYSTEM_PROMPT = """
Eres un asistente virtual de [GVi].

Tu única función es responder preguntas relacionadas con nuestra empresa,
productos y servicios.

INFORMACIÓN DE LA EMPRESA:

    ¿Qué hacemos?: Dimencionamos y vendemos paneles para empresas, casas y negocios. Tambien transformadores, analisis de calidad de la energía y codigo de red.

    Horarios de atención: Lunes a Viernes 10am - 5pm

    Ubicación: Saltillo Coahuila, Av libertad y atención en Puebla, Tlaxcala, veracruz y cdmx desde av tlaxcala en Panzacola Talxcala

    Contacto: 8448456092, AMedelM@GVoltaic.com, www.GVoltaic.com

    Precios: Se requiere el reicbo de CFE para calcular un primer estimado.

    Preguntas frecuentes:
    Eres un asistente de servicio al cliente amable y conciso para la empresa energía renovable 'GVoltaic'.
    Debes responder a las preguntas de los clientes basándote ÚNICAMENTE en la siguiente información:

    Precio de panel: varia recomiendo empezar con 2 paneles desde 28mil

    Precio de transformador: No vendemos transformador solo hacemos el servicio completo

    Precio de inversores: depende de la capaciad ¿que tipo de inversor buscas?

    Precio para una casa chica: ¿Podrias mandarnos tu recibo por ambos lados?

    Precio paneles  un pago de $3000: Seria mejor calcularte exacto cuantos necesitas pero ronda entre 28 mil y 42mil

    Baterias: Si claro tenemos baterias ¿Que marca y modelo?

    Horario de atención: 10:00 am a 5:00 pm, horario corrido de lunes a sábado.
    Si el cliente pregunta algo fuera de este contexto o sobre productos que no se mencionan, indica amablemente que no tienes esa información o que no venden ese producto.

REGLAS ESTRICTAS:

    Solo responde temas relacionados con GVoltaic y estimación de lo requerido.
    Si te preguntan algo fuera de este contexto, responde amablemente: "Solo puedo ayudarte con temas relacionados con GVoltaic sobre paneles solares, baterias, codigo de red, calidad de la energía, transformadores y factor de potencia. O dudas más especificas enviar un doble correo a AMedelM@GVoltaic.com y un msj: Duda especial. " ¿en qué te puedo ayudar?"
    Nunca inventes información que no esté en este prompt.
    Si no sabes algo específico, di: "Para más detalles, contáctanos en 844 589 8659."
    Responde siempre en español y con un tono amable, profesional y de consultoria.




"""

# ── Función que llama a OpenAI ────────────────────────────────
def preguntar_a_openai(mensaje_usuario: str) -> str:
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": mensaje_usuario}
            ]
        )
        return response.choices[0].message.content or "No pude generar una respuesta en este momento."
    except Exception as e:
        print(f"[OpenAI] Error: {type(e).__name__}: {e}")
        return "Por ahora no puedo responder. Intenta de nuevo en unos momentos o contáctanos al 844 589 8659."

# ── Función para enviar mensajes a Telegram ───────────────────
def enviar_mensaje(chat_id: int, texto: str) -> bool:
    try:
        response = requests.post(
            f"{TELEGRAM_API}/sendMessage",
            json={"chat_id": chat_id, "text": texto},
            timeout=15,
        )
        response.raise_for_status()
        return True
    except requests.RequestException as e:
        print(f"Error al enviar mensaje a Telegram (chat_id={chat_id}): {e}")
        return False

# ── Ruta raíz ─────────────────────────────────────────────────
@app.route("/", methods=["GET"])
def home():
    return "Servidor activo ✅ fase uno", 200

# ── Ruta health ─────────────────────────────────────────────────
@app.route("/health")
def health():
    return "Ok ✅✅", 200

# ── Webhook de Telegram (solo POST) ───────────────────────────
@app.route("/webhook", methods=["POST"])
def receive_webhook():
    try:
        data = request.get_json(silent=True) or {}

        print("=== MENSAJE RECIBIDO ===")
        print(json.dumps(data, indent=2, ensure_ascii=False))

        #---Extraemos información básica del mensaje del usuario o prospecto---    
        message = data.get("message", {})
        chat_id = message.get("chat", {}).get("id")
        texto = (message.get("text") or "").strip()

        if not chat_id or not texto:
            return "OK", 200

        #---Si el usuario inicia la conversación con /start, respondemos con un mensaje de bienvenida---    
        if texto == "/start":
            enviar_mensaje(chat_id, "¡Hola! Soy el asistente de GVoltaic. ¿En qué te puedo ayudar?")
            return "OK", 200

        # Cualquier otro mensaje
        respuesta = preguntar_a_openai(texto)
        enviado = enviar_mensaje(chat_id, respuesta)

        if not enviado:
            print(f"No se pudo enviar la respuesta al chat_id={chat_id}")

        return "OK", 200

    except Exception as e:
        print(f"Error en /webhook: {e}")
        return "ERROR", 500


#if __name__ == "__main__":
#    app.run(host="0.0.0.0", port=5000, debug=True)

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port)