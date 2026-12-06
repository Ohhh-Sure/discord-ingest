import os

# Fake config, set BEFORE pipeline.py is imported.
# load_dotenv() never overwrites variables that already exist,
# so tests can never pick up your real token.
os.environ["DISCORD_TOKEN"] = "test-token"
os.environ["CHANNEL_IDS"] = "123"
