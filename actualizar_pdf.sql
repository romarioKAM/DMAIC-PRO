-- Ejecutar una vez en Supabase antes de publicar V3.1. Conserva informes y usuarios existentes.
ALTER TABLE public.dmaic_historial ADD COLUMN IF NOT EXISTS datos jsonb;
GRANT INSERT (datos) ON public.dmaic_historial TO authenticated;
-- La lectura sigue limitada por las políticas RLS existentes.
NOTIFY pgrst, 'reload schema';
