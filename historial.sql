-- Opcional para el historial; ejecutar en el editor SQL de Supabase.
-- Las cuentas y roles no necesitan esta tabla.
create table if not exists public.dmaic_historial (
    id uuid primary key default gen_random_uuid(),
    creado timestamptz not null default now(),
    usuario_id uuid not null default auth.uid(),
    proceso text not null check (length(proceso) between 1 and 200),
    informe text not null check (length(informe) between 1 and 50000)
);

alter table public.dmaic_historial enable row level security;
revoke all on public.dmaic_historial from public, anon, authenticated;
grant select on public.dmaic_historial to authenticated;
grant insert (proceso, informe) on public.dmaic_historial to authenticated;

-- Lee el rol actual, no uno que pueda editar el usuario ni un JWT antiguo.
create or replace function public.dmaic_rol_actual()
returns text
language sql stable security definer
set search_path = ''
as $$
    select case when coalesce(raw_app_meta_data->>'dmaic_disabled','false') = 'true'
        then null else raw_app_meta_data->>'dmaic_role' end
    from auth.users where id = auth.uid()
$$;
revoke all on function public.dmaic_rol_actual() from public, anon, authenticated;
grant execute on function public.dmaic_rol_actual() to authenticated;

drop policy if exists dmaic_leer on public.dmaic_historial;
create policy dmaic_leer on public.dmaic_historial for select to authenticated
using ((select public.dmaic_rol_actual()) = 'Administrador'
       or (usuario_id = (select auth.uid()) and (select public.dmaic_rol_actual()) in ('Supervisor','Técnico','Visitante')));

drop policy if exists dmaic_guardar on public.dmaic_historial;
create policy dmaic_guardar on public.dmaic_historial for insert to authenticated
with check (usuario_id = (select auth.uid()) and (select public.dmaic_rol_actual()) in ('Administrador','Supervisor','Técnico'));
-- Ejecutar una vez en Supabase antes de publicar V3.1. Conserva informes y usuarios existentes.
ALTER TABLE public.dmaic_historial ADD COLUMN IF NOT EXISTS datos jsonb;
GRANT INSERT (datos) ON public.dmaic_historial TO authenticated;
-- La lectura sigue limitada por las políticas RLS existentes.
NOTIFY pgrst, 'reload schema';
