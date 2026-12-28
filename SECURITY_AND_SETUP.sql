-- BM3Dify security hardening migration.
-- Run AFTER the initial schema and AFTER creating the first Auth user.
-- Existing authenticated-shared policies are replaced with role-aware policies.

create or replace function public.is_bm3dify_admin()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1 from public.profiles p
    where p.id = (select auth.uid()) and p.role = 'admin'
  );
$$;

revoke all on function public.is_bm3dify_admin() from public;
grant execute on function public.is_bm3dify_admin() to authenticated;

-- Profiles: users can read their own profile; admins can read all profiles.
drop policy if exists "Users view own profile" on public.profiles;
create policy "Read own profile or admin reads all"
on public.profiles for select to authenticated
using (id = (select auth.uid()) or public.is_bm3dify_admin());

-- Prevent users from changing their own role/profile through the API.
drop policy if exists "Users update own profile" on public.profiles;
create policy "Admin manages profiles"
on public.profiles for all to authenticated
using (public.is_bm3dify_admin())
with check (public.is_bm3dify_admin());

-- Printers and business expenses are admin-managed.
drop policy if exists "Authenticated shared access" on public.printers;
create policy "Authenticated can view printers"
on public.printers for select to authenticated using (true);
create policy "Admin manages printers"
on public.printers for all to authenticated
using (public.is_bm3dify_admin()) with check (public.is_bm3dify_admin());

drop policy if exists "Authenticated shared access" on public.expenses;
create policy "Authenticated can view expenses"
on public.expenses for select to authenticated using (true);
create policy "Admin manages expenses"
on public.expenses for all to authenticated
using (public.is_bm3dify_admin()) with check (public.is_bm3dify_admin());

-- Partners and admins can manage shared products, filament, jobs and orders.
drop policy if exists "Authenticated shared access" on public.filament;
create policy "Authenticated manages filament"
on public.filament for all to authenticated using (true) with check (true);

drop policy if exists "Authenticated shared access" on public.products;
create policy "Authenticated manages products"
on public.products for all to authenticated using (true) with check (true);

drop policy if exists "Authenticated shared access" on public.print_jobs;
create policy "Authenticated manages print jobs"
on public.print_jobs for all to authenticated using (true) with check (true);

drop policy if exists "Authenticated shared access" on public.orders;
create policy "Authenticated manages orders"
on public.orders for all to authenticated using (true) with check (true);

-- IMPORTANT: Promote the first admin manually in SQL after creating that user's
-- account through Supabase Authentication > Users:
-- update public.profiles
-- set role = 'admin'
-- where id = 'PASTE_AUTH_USER_UUID_HERE';
