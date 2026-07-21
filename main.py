import os
import threading
import discord
from discord import app_commands
from discord.ext import commands
from flask import Flask
from groq import Groq

# Configuración de credenciales seguras por variables de entorno
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client_groq = Groq(api_key=GROQ_API_KEY)

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

class Z6Bot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)
        self.system_prompts = {}
        self.roles_ia = {}

    async def setup_hook(self):
        await self.tree.sync()
        print("¡Comandos de Z6 sincronizados con éxito!")

bot = Z6Bot()

@bot.event
async def on_ready():
    print(f"¡Z6 conectado como {bot.user}!")
    for guild in bot.guilds:
        await bot.asegurar_canal_conversaciones(guild)

async def asegurar_canal_conversaciones(self, guild: discord.Guild):
    canal_existente = discord.utils.get(guild.text_channels, name="conversaciones")
    if not canal_existente:
        try:
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
            }
            await guild.create_text_channel("conversaciones", overwrites=overwrites, topic="Registro evolutivo de interacciones y análisis de usuarios por Z6.")
        except Exception as e:
            print(f"No se pudo crear el canal de conversaciones en {guild.name}: {e}")

bot.asegurar_canal_conversaciones = asegurar_canal_conversaciones.__get__(bot, Z6Bot)

def obtener_mapa_servidor(guild: discord.Guild) -> str:
    mapa = "Estructura actual de canales y categorías en este servidor:\n"
    canales_sin_categoria = [c for c in guild.channels if c.category is None]
    if canales_sin_categoria:
        mapa += "📁 [Sin Categoría]\n"
        for canal in sorted(canales_sin_categoria, key=lambda x: x.position):
            mapa += f"  - #{canal.name} (Tipo: {canal.type})\n"

    for categoria in sorted(guild.categories, key=lambda x: x.position):
        mapa += f"📁 Categoría: {categoria.name}\n"
        for canal in sorted(categoria.channels, key=lambda x: x.position):
            mapa += f"  - #{canal.name} (Tipo: {canal.type})\n"
    return mapa

# -------------------------------------------------------------
# 1. COMANDOS DE BARRA (SLASH COMMANDS)
# -------------------------------------------------------------
@bot.tree.command(name="cambiar_personalidad", description="Cambia el System Prompt global del bot Z6.")
@app_commands.describe(nuevo_prompt="Nuevas directrices o enfoque para la IA.")
@app_commands.checks.has_permissions(administrator=True)
async def cambiar_personalidad(interaction: discord.Interaction, nuevo_prompt: str):
    bot.system_prompts[interaction.guild_id] = nuevo_prompt
    await interaction.response.send_message(f"✅ ¡Personalidad de Z6 actualizada!\n> *{nuevo_prompt}*", ephemeral=True)

@cambiar_personalidad.error
async def cambiar_personalidad_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("❌ No tienes permisos de administrador.", ephemeral=True)

@bot.tree.command(name="crear_rol", description="Crea un rol en el servidor y le asigna un propósito de IA.")
@app_commands.describe(nombre_rol="Nombre del rol", permisos="admin, moderador o ninguno", proposito="Comportamiento IA", asignar_a="A quién dárselo (opcional)")
@app_commands.checks.has_permissions(manage_roles=True)
async def crear_rol(interaction: discord.Interaction, nombre_rol: str, permisos: str, proposito: str, asignar_a: discord.Member = None):
    guild = interaction.guild
    perms = discord.Permissions(administrator=True) if "admin" in permisos.lower() else discord.Permissions.general()
    
    try:
        nuevo_rol = await guild.create_role(name=nombre_rol, permissions=perms)
        bot.roles_ia[nuevo_rol.id] = proposito
        msj = f"✨ [Z6] ¡Rol **{nuevo_rol.name}** creado con éxito!\n🎯 **Propósito:** {proposito}"
        if asignar_a:
            await asignar_a.add_roles(nuevo_rol)
            msj += f"\n👤 Asignado a: {asignar_a.mention}"
        await interaction.response.send_message(msj, ephemeral=False)
    except Exception as e:
        await interaction.response.send_message(f"❌ Error al crear el rol: {e}", ephemeral=True)

@crear_rol.error
async def crear_rol_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("❌ No tienes permisos para gestionar roles.", ephemeral=True)

# -------------------------------------------------------------
# 2. CHAT INTELIGENTE Y REGISTRO EN #CONVERSACIONES
# -------------------------------------------------------------
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if bot.user.mentioned_in(message) or message.content.startswith("!ia"):
        texto_limpio = message.content.replace(f"<@{bot.user.id}>", "").replace("!ia", "").strip()
        if not texto_limpio:
            return

        mapa_servidor = obtener_mapa_servidor(message.guild)

        prompt_base = bot.system_prompts.get(
            message.guild.id, 
            "Eres Z6, un representante autorizado y sello de garantía. Tu lealtad y confianza proyectan calidad, seriedad y soporte rápido. En cada interacción, recuerda sutilmente que el usuario está hablando con un representante oficial de Z6."
        )
        
        for rol in message.author.roles:
            if rol.id in bot.roles_ia:
                prompt_base = f"Actúa bajo este estilo manteniendo el sello de calidad Z6: {bot.roles_ia[rol.id]}"
                break

        system_content = (
            f"{prompt_base}\n\n"
            f"Mapa actual de canales y categorías del servidor:\n----------------\n{mapa_servidor}\n----------------\n"
            f"Razona sobre este mapa si el usuario pregunta por la ubicación de un canal, zona o soporte (ej. tickets)."
        )

        async with message.channel.typing():
            try:
                chat_completion = client_groq.chat.completions.create(
                    messages=[
                        {"role": "system", "content": system_content},
                        {"role": "user", "content": texto_limpio}
                    ],
                    model="llama-3.1-8b-instant",
                )
                respuesta = chat_completion.choices[0].message.content
                await message.reply(respuesta)

                analisis_completion = client_groq.chat.completions.create(
                    messages=[
                        {"role": "system", "content": "Analiza brevemente al usuario en base a su mensaje, define su actitud, nivel de consulta y cómo Z6 debería adaptarse para evolucionar en futuras respuestas con él."},
                        {"role": "user", "content": f"Usuario: {message.author.name} | Mensaje: {texto_limpio}"}
                    ],
                    model="llama-3.1-8b-instant",
                )
                perfil_evolutivo = analisis_completion.choices[0].message.content

                canal_conversaciones = discord.utils.get(message.guild.text_channels, name="conversaciones")
                if canal_conversaciones:
                    embed = discord.Embed(title="📊 Evolución de Usuario - Z6", color=0x00FFCC)
                    embed.add_field(name="Usuario", value=message.author.mention, inline=True)
                    embed.add_field(name="Consulta", value=texto_limpio[:100], inline=False)
                    embed.add_field(name="Análisis y Evolución de Z6", value=perfil_evolutivo, inline=False)
                    await canal_conversaciones.send(embed=embed)

            except Exception as e:
                await message.reply(f"Error al procesar la solicitud con Z6: {e}")

    await bot.process_commands(message)


# -------------------------------------------------------------
# 3. CONFIGURACIÓN DEL SERVIDOR WEB FLASK (Obligatorio para Web Service en Render)
# -------------------------------------------------------------
app = Flask(__name__)

@app.route('/')
def home():
    return "¡El bot Z6 está activo y operando como Web Service en la nube!"

def run_flask():
    # Render asigna dinámicamente un puerto a través de la variable de entorno PORT
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)


if __name__ == "__main__":
    # Ejecutamos Flask en un hilo separado (hilo secundario) para que no bloquee el bucle del bot de Discord
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()

    # Ejecutamos el bot de Discord en el hilo principal
    bot.run(DISCORD_TOKEN)
