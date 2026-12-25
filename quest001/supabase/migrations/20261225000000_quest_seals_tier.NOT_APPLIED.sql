-- QUEST-001 witness tiers, Option A. NOT APPLIED.
-- Branch feat/quest001-witness-tiers-a only. Do not run against the live
-- database without Dennis Christie's explicit authorization.
--
-- Adds quest_seals.tier ('house' | 'independent'). The tier is decided by the
-- quest-evidence function from the envelope pubkey and the manifest's
-- witness_tiers.house.keys; it is never taken from the envelope.
-- Existing rows (none expected for QUEST-001) default to 'independent'.
-- quest_append stores p_seal->>'tier' when present, else 'independent', so the
-- currently deployed function keeps working if this were applied first.
-- Nothing here moves HHC.

alter table public.quest_seals
  add column if not exists tier text not null default 'independent';

alter table public.quest_seals
  drop constraint if exists quest_seals_tier_check;
alter table public.quest_seals
  add constraint quest_seals_tier_check check (tier in ('house', 'independent'));

create or replace function public.quest_append(
  p_quest_id text, p_seq int, p_event text, p_payload jsonb, p_prev_hash text,
  p_record_hash text, p_created_at text, p_seal jsonb
) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  v_tip_seq int; v_tip_hash text; v_is_test boolean;
begin
  perform pg_advisory_xact_lock(hashtextextended('quest_chronicle:' || p_quest_id, 0));
  select is_test into v_is_test from public.quest_manifests where quest_id = p_quest_id;
  if not found then raise exception 'unknown_quest' using errcode = 'P0002'; end if;
  select seq, record_hash into v_tip_seq, v_tip_hash from public.quest_chronicle
    where quest_id = p_quest_id order by seq desc limit 1;
  if not found then v_tip_seq := -1; v_tip_hash := repeat('0', 64); end if;
  if p_seq <> v_tip_seq + 1 or p_prev_hash <> v_tip_hash then
    raise exception 'chain_conflict' using errcode = '40001';
  end if;
  if p_seal is not null then
    insert into public.quest_seals (quest_id, request_id, nonce, key_id, pubkey, operator, operator_norm,
      failure_mode, failure_mode_norm, sealed_output, envelope, envelope_sha256, received_at, chronicle_seq, is_test, tier)
    values (p_quest_id, p_seal->>'request_id', p_seal->>'nonce', p_seal->>'key_id', p_seal->>'pubkey',
      p_seal->>'operator', p_seal->>'operator_norm', p_seal->>'failure_mode', p_seal->>'failure_mode_norm',
      p_seal->>'sealed_output', p_seal->'envelope', p_seal->>'envelope_sha256', p_created_at, p_seq, v_is_test,
      coalesce(p_seal->>'tier', 'independent'));
  end if;
  insert into public.quest_chronicle (quest_id, seq, event, payload, prev_hash, record_hash, created_at, is_test)
  values (p_quest_id, p_seq, p_event, p_payload, p_prev_hash, p_record_hash, p_created_at, v_is_test);
  return jsonb_build_object('quest_id', p_quest_id, 'seq', p_seq, 'record_hash', p_record_hash);
end $$;

revoke all on function public.quest_append(text,int,text,jsonb,text,text,text,jsonb) from public, anon, authenticated;
grant execute on function public.quest_append(text,int,text,jsonb,text,text,text,jsonb) to service_role;
