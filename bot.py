import discord
from discord import app_commands
import asyncio
import aiohttp
import traceback
import sys
import os

print("Starting Discord Roblox Cookie Refresher Bot...")
print("Installing required packages if needed...")

# Install required packages
try:
    import discord
    import aiohttp
    print("✓ All packages are already installed")
except ImportError:
    print("Installing missing packages...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "discord.py", "aiohttp"])
    import discord
    import aiohttp
    print("✓ Packages installed successfully")

class RobloxCookieRefresher:
    def __init__(self, cookie: str) -> None:
        self.cookie = cookie
        self.xcsrf_token = None
        self.rbx_authentication_ticket = None

    async def start_process(self) -> str:
        await self.get_csrf_token()
        await self.get_rbx_authentication_ticket()
        return await self.get_set_cookie()

    async def get_set_cookie(self) -> str:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://auth.roblox.com/v1/authentication-ticket/redeem",
                headers={"rbxauthenticationnegotiation": "1"},
                json={"authenticationTicket": self.rbx_authentication_ticket}
            ) as response:
                set_cookie_header = response.headers.get("set-cookie")
                if not set_cookie_header:
                    error_text = await response.text()
                    raise ValueError(f"Failed to get set-cookie. Status: {response.status}. Response: {error_text}")
                return set_cookie_header.split(".ROBLOSECURITY=")[1].split(";")[0]

    async def get_rbx_authentication_ticket(self) -> str:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://auth.roblox.com/v1/authentication-ticket",
                headers={
                    "rbxauthenticationnegotiation": "1",
                    "referer": "https://www.roblox.com/camel",
                    "Content-Type": "application/json",
                    "x-csrf-token": self.xcsrf_token
                },
                cookies={".ROBLOSECURITY": self.cookie}
            ) as response:
                ticket = response.headers.get("rbx-authentication-ticket")
                if not ticket:
                    error_text = await response.text()
                    raise ValueError(f"Failed to get authentication ticket. Status: {response.status}. Response: {error_text}")
                self.rbx_authentication_ticket = ticket
                return ticket

    async def get_csrf_token(self) -> str:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://auth.roblox.com/v2/logout",
                cookies={".ROBLOSECURITY": self.cookie}
            ) as response:
                xcsrf_token = response.headers.get("x-csrf-token")
                if not xcsrf_token:
                    error_text = await response.text()
                    raise ValueError(f"Failed to get CSRF token. Status: {response.status}. Response: {error_text}")
                self.xcsrf_token = xcsrf_token
                return xcsrf_token

    async def get_user_info(self) -> dict:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://users.roblox.com/v1/users/authenticated",
                cookies={".ROBLOSECURITY": self.cookie}
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise ValueError(f"Failed to get user info. Status: {response.status}. Response: {error_text}")

# Create bot class
class CookieBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()
        print("✓ Slash commands synced with Discord")

    async def on_ready(self):
        print(f'✓ Bot is ready! Logged in as {self.user}')
        print(f'✓ Invite URL: https://discord.com/oauth2/authorize?client_id={self.user.id}&scope=bot%20applications.commands&permissions=3072')
        print('✓ Use /refresh in your server to refresh a Roblox cookie')

# Initialize bot
bot = CookieBot()

@bot.tree.command(name="refresh", description="Refresh your Roblox cookie")
@app_commands.describe(cookie="Your .ROBLOSECURITY cookie")
async def refresh_command(interaction: discord.Interaction, cookie: str):
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Validate cookie
        if not cookie or len(cookie) < 50:
            await interaction.followup.send("❌ Please provide a valid .ROBLOSECURITY cookie (it should be quite long).", ephemeral=True)
            return
        
        # Check if we can DM the user
        try:
            dm_channel = await interaction.user.create_dm()
            await dm_channel.send("🔐 Starting Roblox cookie refresh process...")
        except:
            await interaction.followup.send("❌ I can't send you DMs. Please enable DMs from server members and try again.", ephemeral=True)
            return
        
        # Process the cookie refresh
        refresher = RobloxCookieRefresher(cookie)
        new_cookie = await refresher.start_process()
        user_info = await refresher.get_user_info()
        
        # Create success embed
        embed = discord.Embed(
            title="✅ Cookie Refreshed Successfully",
            color=0x00ff00,
            description=f"**Account:** {user_info.get('name', 'Unknown')} (ID: {user_info.get('id', 'Unknown')})"
        )
        embed.add_field(
            name="New Cookie",
            value=f"```{new_cookie}```",
            inline=False
        )
        embed.set_footer(text="Keep this secure! Do not share with anyone.")
        
        await dm_channel.send(embed=embed)
        await interaction.followup.send("✅ Check your DMs for the refreshed cookie!", ephemeral=True)
        
    except Exception as e:
        error_msg = f"❌ Error: {str(e)}"
        print(f"Command error: {traceback.format_exc()}")
        
        try:
            await interaction.followup.send(error_msg, ephemeral=True)
        except:
            try:
                dm_channel = await interaction.user.create_dm()
                await dm_channel.send(error_msg)
            except:
                pass

# Main execution with error handling
def main():
    print("\n" + "="*50)
    print("Discord Roblox Cookie Refresher Bot")
    print("="*50)
    
    # Get bot token
    token = None
    if os.path.exists("token.txt"):
        try:
            with open("token.txt", "r") as f:
                token = f.read().strip()
            print("✓ Found token in token.txt file")
        except:
            pass
    
    if not token:
        token = input("Please enter your Discord bot token: ").strip()
        if token:
            save = input("Save token to token.txt for future use? (y/n): ").lower()
            if save == 'y':
                with open("token.txt", "w") as f:
                    f.write(token)
                print("✓ Token saved to token.txt")
    
    if not token:
        print("❌ No token provided. Exiting.")
        input("Press Enter to exit...")
        return
    
    print("Starting bot...")
    
    try:
        bot.run(token)
    except discord.LoginFailure:
        print("❌ Invalid bot token. Please check your token and try again.")
        if os.path.exists("token.txt"):
            os.remove("token.txt")
            print("✓ Removed invalid token.txt file")
    except KeyboardInterrupt:
        print("\n✓ Bot stopped by user")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        print(f"Full error: {traceback.format_exc()}")
    finally:
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()
