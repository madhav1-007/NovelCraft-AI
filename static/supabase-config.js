// Public browser configuration for the linked Supabase project.
// Publishable keys are designed for client-side use; database access is protected by RLS.
// Never replace this with a Supabase secret/service_role key.
const SUPABASE_URL = "https://gqzuxdhxnpqpvvmmgufv.supabase.co";
const SUPABASE_PUBLISHABLE_KEY = "sb_publishable_GgnRH9QqRq8xxsrj0E91hQ_qIRt8D6k";

if (!window.supabase?.createClient) {
  throw new Error("Supabase JS did not load. Check your internet connection and the Supabase CDN script.");
}
const supabaseClient = window.supabase.createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY);
