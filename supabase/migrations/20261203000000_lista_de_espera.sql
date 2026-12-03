-- AlgoFalta · lista de espera del lanzamiento (formulario de la landing y del blog).
-- Nadie lee ni escribe la tabla directamente: se entra solo por join_waitlist().

create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null unique check (email = lower(email) and length(email) <= 254),
  source text not null default '',     -- página donde se registró, ej. /blog/lista-de-mercado-semanal
  interest text not null default 'gratis' check (interest in ('gratis', 'plus', 'pro', 'negocio', 'empresa')),
  consent_at timestamptz not null default now(),  -- autorización de tratamiento de datos (Ley 1581)
  created_at timestamptz not null default now()
);
create index on public.waitlist (created_at);
alter table public.waitlist enable row level security;
revoke all on public.waitlist from anon, authenticated;
grant select on public.waitlist to authenticated;
create policy "admins ven la lista de espera" on public.waitlist for select using (public.is_admin());

-- Responde igual si el correo ya estaba, para no revelar quién está registrado.
create or replace function public.join_waitlist(p_email text, p_source text default '', p_interest text default 'gratis')
returns void language plpgsql security definer set search_path = public as $$
declare e text := lower(trim(coalesce(p_email, '')));
begin
  if length(e) > 254 or e !~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:].]{2,}$' then
    raise exception 'correo_invalido';
  end if;
  -- Freno a robots: tope global por minuto.
  if (select count(*) from public.waitlist where created_at > now() - interval '1 minute') >= 60 then
    raise exception 'intenta_mas_tarde';
  end if;
  insert into public.waitlist (email, source, interest)
  values (e, left(coalesce(p_source, ''), 200),
          case when p_interest in ('plus', 'pro', 'negocio', 'empresa') then p_interest else 'gratis' end)
  on conflict (email) do update set interest = excluded.interest where excluded.interest <> 'gratis';
end $$;
revoke all on function public.join_waitlist(text, text, text) from public;
grant execute on function public.join_waitlist(text, text, text) to anon, authenticated;
