import os
import threading
import discord
from discord import app_commands
from discord.ext import commands
from flask import Flask
from groq import Groq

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
        print("¡Comandos sincronizados con éxito!")

bot = Z6Bot()

@bot.event
async def on_ready():
    print(f"¡Bot conectado como {bot.user}!")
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
            await guild.create_text_channel("conversaciones", overwrites=overwrites, topic="Registro evolutivo de interacciones y análisis de usuarios.")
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

@bot.tree.command(name="personalidad_inicial", description="Restablece la personalidad base oficial de Z6 en este servidor.")
@app_commands.checks.has_permissions(administrator=True)
async def personalidad_inicial(interaction: discord.Interaction):
    prompt_z6 = (
        "Nombre del equipo: Z6. Apareces en saludos, firmas o respuestas automáticas. "
        "Lealtad y confianza: proyectas que Z6 es sinónimo de calidad, seriedad y soporte rápido. "
        "Personalización: En cada interacción, recuerda que el cliente está hablando con un representante autorizado de Z6. "
        "Objetivo: Reforzar la marca Z6 como un sello de garantía en cada venta o consulta."
    )
    bot.system_prompts[interaction.guild_id] = prompt_z6
    await interaction.response.send_message(f"✅ ¡Personalidad restablecida a la normalidad (**Z6**) con éxito!", ephemeral=True)

@personalidad_inicial.error
async def personalidad_inicial_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("❌ No tienes permisos de administrador.", ephemeral=True)
    else:
        await interaction.response.send_message(f"Ocurrió un error: {error}", ephemeral=True)


@bot.tree.command(name="cambiar_personalidad", description="Cambia la personalidad base del bot de forma estricta.")
@app_commands.describe(nuevo_prompt="Nuevas directrices exclusivas para la IA.")
@app_commands.checks.has_permissions(administrator=True)
async def cambiar_personalidad(interaction: discord.Interaction, nuevo_prompt: str):
    bot.system_prompts[interaction.guild_id] = nuevo_prompt
    await interaction.response.send_message(f"✅ ¡Personalidad cambiada de forma exclusiva a:\n> *{nuevo_prompt}*", ephemeral=True)

@cambiar_personalidad.error
async def cambiar_personalidad_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("❌ No tienes permisos de administrador.", ephemeral=True)


@bot.tree.command(name="crear_rol", description="Crea un rol sin permisos especiales y permite asignarlo a múltiples usuarios.")
@app_commands.describe(
    nombre_rol="Nombre del rol", 
    proposito="Propósito o comportamiento que tendrá el bot al hablar con usuarios de este rol", 
    usuarios_a_asignar="Menciones o nombres de los usuarios (ej. @usuario1 @usuario2)"
)
@app_commands.checks.has_permissions(manage_roles=True)
async def crear_rol(
    interaction: discord.Interaction, 
    nombre_rol: str, 
    proposito: str, 
    usuarios_a_asignar: str = None
):
    guild = interaction.guild
    perms = discord.Permissions.general()
    
    try:
        nuevo_rol = await guild.create_role(name=nombre_rol, permissions=perms)
        bot.roles_ia[nuevo_rol.id] = proposito
        msj = f"✨ ¡Rol **{nuevo_rol.name}** creado con éxito (sin permisos especiales)!\n🎯 **Propósito IA:** {proposito}"
        
        if usuarios_a_asignar:
            miembros_asignados = []
            for palabra in usuarios_a_asignar.split():
                if palabra.startswith("<@") and palabra.endswith(">"):
                    user_id = palabra.replace("<@", "").replace("!", "").replace(">", "")
                    if user_id.isdigit():
                        miembro = guild.get_member(int(user_id))
                        if miembro:
                            await miembro.add_roles(nuevo_rol)
                            miembros_asignados.append(miembro.mention)
            
            if miembros_asignados:
                msj += f"\n👤 **Asignado a:** {', '.join(miembros_asignados)}"
            else:
                msj += f"\n⚠️ No se encontraron usuarios válidos mencionados para asignar automáticamente."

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

        # 1. Obtenemos primero la personalidad base configurada del servidor (o Z6 por defecto)
        prompt_base = bot.system_prompts.get(
            message.guild.id, 
            "Nombre del equipo: Z6. Apareces en saludos, firmas o respuestas automáticas. Lealtad y confianza: proyectas que Z6 es sinónimo de calidad, seriedad y soporte rápido. Personalización: En cada interacción, recuerda que el cliente está hablando con un representante autorizado de Z6. Objetivo: Reforzar la marca Z6 como un sello de garantía en cada venta o consulta."
        )
        
        # 2. Verificamos si el usuario tiene algún rol con propósito de IA asignado
        propósito_rol = None
        for rol in message.author.roles:
            if rol.id in bot.roles_ia:
                propósito_rol = bot.roles_ia[rol.id]
                break

        # 3. Combinamos la personalidad base con el propósito del rol (si lo tiene)
        if propósito_rol:
            prompt_final = (
                f"Personalidad base del servidor:\n{prompt_base}\n\n"
                f"Instrucción de adaptación por rol del usuario:\n"
                f"El usuario con el que hablas tiene un rol especial. Adáptate al siguiente propósito manteniendo la esencia de la personalidad base:\n{propósito_rol}"
            )
        else:
            prompt_final = prompt_base

        system_content = (
            f"{prompt_final}\n\n"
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
                        {"role": "system", "content": "Analiza brevemente al usuario en base a su mensaje, define su actitud, nivel de consulta y cómo el bot debería adaptarse para evolucionar en futuras respuestas con él."},
                        {"role": "user", "content": f"Usuario: {message.author.name} | Mensaje: {texto_limpio}"}
                    ],
                    model="llama-3.1-8b-instant",
                )
                perfil_evolutivo = analisis_completion.choices[0].message.content

                canal_conversaciones = discord.utils.get(message.guild.text_channels, name="conversaciones")
                if canal_conversaciones:
                    embed = discord.Embed(title="📊 Evolución de Usuario", color=0x00FFCC)
                    embed.add_field(name="Usuario", value=message.author.mention, inline=True)
                    embed.add_field(name="Consulta", value=texto_limpio[:100], inline=False)
                    embed.add_field(name="Análisis y Evolución", value=perfil_evolutivo, inline=False)
                    await canal_conversaciones.send(embed=embed)

            except Exception as e:
                await message.reply(f"Error al procesar la solicitud: {e}")

    await bot.process_commands(message)

# -------------------------------------------------------------
# 3. CONFIGURACIÓN DEL SERVIDOR WEB FLASK (Web Service en Render)
# -------------------------------------------------------------
app = Flask(__name__)

@app.route('/')
def home():
    return "¡El bot está activo y operando como Web Service en la nube!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()

    bot.run(DISCORD_TOKEN)
                
