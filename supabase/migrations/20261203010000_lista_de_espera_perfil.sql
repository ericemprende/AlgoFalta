-- AlgoFalta · datos opcionales de perfil en la lista de espera (segundo paso del formulario).

alter table public.waitlist
  add column name text,
  add column whatsapp text check (whatsapp ~ '^\+[0-9]{7,15}$'),
  add column whatsapp_ok_at timestamptz,   -- autorización expresa para escribirle por WhatsApp
  add column country text check (country ~ '^[A-Z]{2}$'),
  add column age_range text check (age_range in ('18-24', '25-34', '35-44', '45-59', '60+')),
  add column household text check (household in ('solo', 'pareja', 'hijos', 'familiares', 'roommates', 'negocio')),
  add column profile_token uuid not null default gen_random_uuid(),
  add column profile_at timestamptz;

-- Ahora devuelve una llave para completar el perfil. Si el correo ya estaba, devuelve una
-- cualquiera: no revela quién está inscrito ni deja cambiar los datos de otra persona.
drop function public.join_waitlist(text, text, text);
create function public.join_waitlist(p_email text, p_source text default '', p_interest text default 'gratis')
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
  if t is null and p_interest in ('plus', 'pro', 'negocio', 'empresa') then
    update public.waitlist set interest = p_interest where email = e;
  end if;
  return coalesce(t, gen_random_uuid());
end $$;
revoke all on function public.join_waitlist(text, text, text) from public;
grant execute on function public.join_waitlist(text, text, text) to anon, authenticated;

-- Guarda el perfil una sola vez y solo durante el día siguiente a la inscripción.
create function public.complete_waitlist(p_token uuid, p_name text default null, p_whatsapp text default null,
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
  where profile_token = p_token and profile_at is null and created_at > now() - interval '1 day';
end $$;
revoke all on function public.complete_waitlist(uuid, text, text, boolean, text, text, text) from public;
grant execute on function public.complete_waitlist(uuid, text, text, boolean, text, text, text) to anon, authenticated;
