-- AlgoFalta · quien ya está en la lista sin datos de perfil puede volver y completarlos.
-- Un perfil ya guardado sigue sin poder cambiarse: en ese caso se devuelve una llave cualquiera.

create or replace function public.join_waitlist(p_email text, p_source text default '', p_interest text default 'gratis')
returns uuid language plpgsql security definer set search_path = public as $$
declare e text := lower(trim(coalesce(p_email, ''))); t uuid;
begin
  if length(e) > 254 or e !~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:].]{2,}$' then
    raise exception 'correo_invalido';
  end if;
  if (select count(*) from public.waitlist where created_at > now() - interval '1 minute') >= 60 then
    raise exception 'intenta_mas_tarde';
  end if;
  insert into public.waitlist (email, source, interest)
  values (e, left(coalesce(p_source, ''), 200),
          case when p_interest in ('plus', 'pro', 'negocio', 'empresa') then p_interest else 'gratis' end)
  on conflict (email) do nothing
  returning profile_token into t;
  if t is null then
    if p_interest in ('plus', 'pro', 'negocio', 'empresa') then
      update public.waitlist set interest = p_interest where email = e;
    end if;
    select profile_token into t from public.waitlist where email = e and profile_at is null;
  end if;
  return coalesce(t, gen_random_uuid());
end $$;

-- Igual que antes, sin el límite de un día desde la inscripción.
create or replace function public.complete_waitlist(p_token uuid, p_name text default null, p_whatsapp text default null,
  p_whatsapp_ok boolean default false, p_country text default null, p_age text default null, p_household text default null)
returns void language plpgsql security definer set search_path = public as $$
declare w text := nullif(regexp_replace(coalesce(p_whatsapp, ''), '[^0-9+]', '', 'g'), '');
begin
  if w is not null and w !~ '^\+[0-9]{7,15}$' then raise exception 'whatsapp_invalido'; end if;
  if w is not null and not coalesce(p_whatsapp_ok, false) then raise exception 'falta_autorizacion'; end if;
  update public.waitlist set
    name = nullif(left(trim(coalesce(p_name, '')), 80), ''),
    whatsapp = w,
    whatsapp_ok_at = case when w is not null then now() end,
    country = case when p_country ~ '^[A-Z]{2}$' then p_country end,
    age_range = case when p_age in ('18-24', '25-34', '35-44', '45-59', '60+') then p_age end,
    household = case when p_household in ('solo', 'pareja', 'hijos', 'familiares', 'roommates', 'negocio') then p_household end,
    profile_at = now()
  where profile_token = p_token and profile_at is null;
end $$;
