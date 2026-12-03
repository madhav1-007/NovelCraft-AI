
from supabase import create_client
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv(override=True)

# Get Supabase credentials
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")


# Create Supabase connection
def get_supabase():

    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("Supabase credentials are missing!")

    supabase = create_client(
        SUPABASE_URL,
        SUPABASE_KEY
    )

    return supabase
