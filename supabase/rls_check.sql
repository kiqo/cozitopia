begin;

create function public.rls_check_login(user_id uuid, user_email text)
returns void
language plpgsql
as $$
begin
    perform set_config(
        'request.jwt.claims',
        json_build_object('sub', user_id, 'email', user_email, 'role', 'authenticated')::text,
        true
    );
end;
$$;

create function public.rls_check_expect(statement text, expected text)
returns void
language plpgsql
as $$
declare
    actual text := 'no error';
begin
    begin
        execute statement;
    exception
        when others then
            actual := sqlerrm;
    end;
    if actual <> expected then
        raise exception 'ASSERT expected % but got %', expected, actual;
    end if;
end;
$$;

insert into auth.users (id, email, raw_user_meta_data) values
    ('00000000-0000-0000-0000-00000000000a', 'a@example.test', '{}'),
    ('00000000-0000-0000-0000-00000000000b', 'b@example.test', '{"display_name": "Bea"}'),
    ('00000000-0000-0000-0000-00000000000c', 'c@example.test', '{}');

do $$
begin
    assert (select count(*) from public.profiles
            where email like '%@example.test') = 3, 'profiles trigger';
    assert (select display_name from public.profiles
            where email = 'b@example.test') = 'Bea', 'display_name metadata';
    assert (select display_name from public.profiles
            where email = 'a@example.test') = 'a', 'display_name fallback';
    assert (select count(*) from public.profiles
            where email like '%@example.test' and preferred_weekday = 7
                and preferred_start_time = '10:00' and latest_end_time = '18:00') = 3,
        'preferences default to Sunday 10:00 to 18:00';
end;
$$;

insert into auth.users (id, email, raw_user_meta_data) values
    ('00000000-0000-0000-0000-00000000000d', 'dora@example.test', '{"display_name": "Dora"}'),
    ('00000000-0000-0000-0000-00000000000e', 'emil@example.test', '{"display_name": "Emil"}');

insert into public.homes (id, name, created_by) values
    ('00000000-0000-0000-0000-0000000000d0', 'Docs Home', '00000000-0000-0000-0000-00000000000d');

insert into public.home_members (home_id, user_id, role) values
    ('00000000-0000-0000-0000-0000000000d0', '00000000-0000-0000-0000-00000000000d', 'ADMIN'),
    ('00000000-0000-0000-0000-0000000000d0', '00000000-0000-0000-0000-00000000000e', 'HOMIE');

insert into public.doc_libraries (repo, home_id) values ('cozitopia-docs', '00000000-0000-0000-0000-0000000000d0');

insert into public.docs (
    id, home_id, number, slug, title, lang, summary, locations, tags, body, author, created, updated, deleted_at
)
values
    ('00000000-0000-0000-0000-0000000000d1', '00000000-0000-0000-0000-0000000000d0', 1, 'roof-care', 'Roof care', 'en', 'Keep the gutter clean',
        '{outdoor/roof}', '{roof,winter}', 'Clean the gutter[^1].', 'Dora', '2026-11-01', '2026-11-02', null),
    ('00000000-0000-0000-0000-0000000000d2', '00000000-0000-0000-0000-0000000000d0', 2, 'old-boiler', 'Old boiler', 'de', 'Replaced',
        '{indoor/basement}', '{heating}', 'Gone.', 'Dora', '2025-01-01', '2025-01-01', now()),
    ('00000000-0000-0000-0000-0000000000d3', '00000000-0000-0000-0000-0000000000d0', 3, 'many-tags', 'Many Tags', 'en', '',
        '{}', '{t1,t2,t3,t4,t5,t6,t7,t8,t9}', 'Text.', 'Emil', '2026-11-01', '2026-11-01', null);

insert into public.doc_assets (doc_id, name, content_type, data_base64) values
    ('00000000-0000-0000-0000-0000000000d1', 'mermaid-0.svg', 'image/svg+xml', 'PHN2Zy8+'),
    ('00000000-0000-0000-0000-0000000000d2', 'mermaid-0.svg', 'image/svg+xml', 'PHN2Zy8+');

insert into public.doc_tags (doc_id, tag, created_by) values
    ('00000000-0000-0000-0000-0000000000d1', 'gutter', '00000000-0000-0000-0000-00000000000e'),
    ('00000000-0000-0000-0000-0000000000d2', 'hidden', '00000000-0000-0000-0000-00000000000e');

insert into public.doc_comments (doc_id, author_id, body) values
    ('00000000-0000-0000-0000-0000000000d1', '00000000-0000-0000-0000-00000000000e', 'Add a photo of the gutter'),
    ('00000000-0000-0000-0000-0000000000d2', '00000000-0000-0000-0000-00000000000e', 'Comment on a deleted Doc');

set local role authenticated;

select public.rls_check_login('00000000-0000-0000-0000-00000000000a', 'a@example.test');

do $$
declare
    new_home public.homes;
begin
    update public.profiles
    set preferred_weekday = 1, preferred_start_time = '17:00', latest_end_time = '22:00'
    where id = '00000000-0000-0000-0000-00000000000a';
    assert (select preferred_weekday from public.profiles
            where id = '00000000-0000-0000-0000-00000000000a') = 1
        and (select preferred_start_time from public.profiles
            where id = '00000000-0000-0000-0000-00000000000a') = '17:00'
        and (select latest_end_time from public.profiles
            where id = '00000000-0000-0000-0000-00000000000a') = '22:00',
        'user changes own preferences';
    perform public.rls_check_expect(
        format('update public.profiles set preferred_weekday = 8 where id = %L',
            '00000000-0000-0000-0000-00000000000a'),
        'new row for relation "profiles" violates check constraint "profiles_preferred_weekday_check"'
    );
    new_home := public.create_home('  Beach House ');
    assert new_home.name = 'Beach House', 'home name is trimmed';
    perform set_config('rls_check.home', new_home.id::text, true);
    insert into public.tasks (
        home_id, what, location, frequency_text, duration_minutes,
        assignee_kind, assignee_ids, recurrence, next_date, start_time
    )
    values (new_home.id, 'Vacuum', '', '', 0, 'UNASSIGNED', '{}', '{}'::jsonb, current_date, '10:00');
    perform public.invite_homie(new_home.id, '  B@Example.test ', 'HOMIE');
    assert (select count(*) from public.invitations) = 1, 'admin sees invitation';
    assert (select count(*) from public.profiles) = 1, 'no shared home yet';
    perform public.rls_check_expect(
        format('select public.invite_homie(%L, %L, %L)',
            new_home.id, 'b@example.test', 'HOMIE'),
        'DUPLICATE_INVITATION'
    );
    perform public.rls_check_expect(
        format('select public.invite_homie(%L, %L, %L)', new_home.id, 'd@example.test', 'OWNER'),
        'INVALID_ROLE'
    );
    perform public.rls_check_expect(
        format('select public.invite_homie(%L, %L, %L)', new_home.id, '   ', 'HOMIE'),
        'INVALID_EMAIL'
    );
end;
$$;

select public.rls_check_login('00000000-0000-0000-0000-00000000000b', 'b@example.test');

do $$
declare
    target_home uuid := current_setting('rls_check.home')::uuid;
    affected bigint;
begin
    assert (select count(*) from public.tasks) = 0, 'outsider sees no tasks';
    assert (select count(*) from public.home_members) = 0, 'outsider sees no members';
    assert (select count(*) from public.homes) = 1, 'home visible through invitation';
    assert (select count(*) from public.invitations) = 1, 'invitee sees invitation';
    perform public.rls_check_expect(
        format('select public.invite_homie(%L, %L, %L)', target_home, 'c@example.test', 'HOMIE'),
        'NOT_ADMIN'
    );
    perform public.rls_check_expect(
        format('select public.save_tasks(%L, %L)', target_home, '[]'),
        'NOT_MEMBER'
    );
    perform public.rls_check_expect(
        format('select public.accept_invitation(%L)', gen_random_uuid()),
        'INVITATION_NOT_FOUND'
    );
    update public.homes set name = 'Hijacked' where id = target_home;
    get diagnostics affected = row_count;
    assert affected = 0, 'outsider cannot rename home';
    perform public.accept_invitation((select id from public.invitations));
    assert (select count(*) from public.tasks) = 1, 'tasks visible after accept';
    assert (select count(*) from public.home_members) = 2, 'members visible after accept';
    assert (select count(*) from public.profiles) = 2, 'shared-home profiles visible';
    update public.profiles set preferred_weekday = 2, latest_end_time = '23:00'
    where id = '00000000-0000-0000-0000-00000000000a';
    get diagnostics affected = row_count;
    assert affected = 0, 'homie cannot change another weekday';
    assert (select preferred_weekday from public.profiles
            where id = '00000000-0000-0000-0000-00000000000a') = 1,
        'other preferences unchanged';
    assert (select role from public.home_members
            where user_id = '00000000-0000-0000-0000-00000000000b') = 'HOMIE',
        'role comes from invitation';
    update public.home_members set role = 'HOMIE'
    where user_id = '00000000-0000-0000-0000-00000000000a';
    get diagnostics affected = row_count;
    assert affected = 0, 'homie cannot demote admin';
    delete from public.home_members
    where user_id = '00000000-0000-0000-0000-00000000000a';
    get diagnostics affected = row_count;
    assert affected = 0, 'homie cannot remove admin';
    perform public.rls_check_expect(
        format('select public.invite_homie(%L, %L, %L)', target_home, 'c@example.test', 'HOMIE'),
        'NOT_ADMIN'
    );
end;
$$;

select public.rls_check_login('00000000-0000-0000-0000-00000000000c', 'c@example.test');

do $$
begin
    assert (select count(*) from public.homes) = 0, 'stranger sees no homes';
    assert (select count(*) from public.tasks) = 0, 'stranger sees no tasks';
    assert (select count(*) from public.home_members) = 0, 'stranger sees no members';
    assert (select count(*) from public.invitations) = 0, 'stranger sees no invitations';
end;
$$;

select public.rls_check_login('00000000-0000-0000-0000-00000000000a', 'a@example.test');

do $$
declare
    target_home uuid := current_setting('rls_check.home')::uuid;
begin
    perform public.rls_check_expect(
        format('update public.home_members set role = %L where user_id = %L',
            'HOMIE', '00000000-0000-0000-0000-00000000000a'),
        'LAST_ADMIN'
    );
    perform public.rls_check_expect(
        format('delete from public.home_members where user_id = %L',
            '00000000-0000-0000-0000-00000000000a'),
        'LAST_ADMIN'
    );
    perform public.rls_check_expect(
        format('select public.invite_homie(%L, %L, %L)', target_home, ' B@example.TEST', 'HOMIE'),
        'ALREADY_MEMBER'
    );
    perform public.save_tasks(
        target_home,
        '[{"what": "First", "location": "Kitchen", "frequency_text": "Weekly", "duration_minutes": 30,
           "assignee_kind": "EVERYONE", "recurrence": {}, "next_date": "2026-10-17", "start_time": "16:00"},
          {"what": "Second", "location": "", "frequency_text": "", "duration_minutes": 0,
           "assignee_kind": "PEOPLE", "assignee_ids": ["00000000-0000-0000-0000-00000000000b"],
           "recurrence": {}, "next_date": "2026-10-18", "start_time": "10:00"}]'::jsonb
    );
    assert (select count(*) from public.tasks) = 2, 'first batch saved';
    assert (select start_time from public.tasks where what = 'First') = '16:00',
        'start_time round-trips';
    perform public.save_tasks(
        target_home,
        '[{"what": "Third", "location": "", "frequency_text": "", "duration_minutes": 0,
           "assignee_kind": "UNASSIGNED", "recurrence": {}, "next_date": "2026-10-19", "start_time": "10:00"}]'::jsonb
    );
    assert (select count(*) from public.tasks) = 1, 'second batch replaces first';
    assert (select what from public.tasks) = 'Third', 'only second batch remains';
    perform public.save_tasks(target_home, '[]'::jsonb);
    assert (select count(*) from public.tasks) = 0, 'empty array clears tasks';
    update public.home_members set role = 'ADMIN'
    where user_id = '00000000-0000-0000-0000-00000000000b';
    update public.home_members set role = 'HOMIE'
    where user_id = '00000000-0000-0000-0000-00000000000a';
    assert (select role from public.home_members
            where user_id = '00000000-0000-0000-0000-00000000000a') = 'HOMIE',
        'admin can demote when another admin remains';
end;
$$;

select public.rls_check_login('00000000-0000-0000-0000-00000000000d', 'dora@example.test');

do $$
declare
    live_doc uuid := '00000000-0000-0000-0000-0000000000d1';
    deleted_doc uuid := '00000000-0000-0000-0000-0000000000d2';
    full_doc uuid := '00000000-0000-0000-0000-0000000000d3';
    affected bigint;
begin
    assert (select count(*) from public.docs) = 2, 'homie reads the live docs of the home';
    assert not exists (select 1 from public.docs where id = deleted_doc), 'soft-deleted doc is invisible';
    assert (select count(*) from public.doc_assets) = 1, 'homie reads assets of live docs only';
    assert (select count(*) from public.doc_tags) = 1, 'homie reads app tags of live docs only';
    assert (select count(*) from public.doc_comments) = 1, 'homie reads comments of live docs only';
    assert (select display_name from public.profiles where id = '00000000-0000-0000-0000-00000000000e') = 'Emil',
        'comment author name is visible';
    perform public.rls_check_expect('select 1 from public.doc_libraries', 'permission denied for table doc_libraries');
    perform public.rls_check_expect(
        format('insert into public.docs (home_id, number, slug, title, lang, summary, locations, tags, body,
                author, created, updated) values (%L, 9, %L, %L, %L, %L, %L, %L, %L, %L, %L, %L)',
            '00000000-0000-0000-0000-0000000000d0', 'new', 'New', 'en', '', '{}', '{}', '', 'Dora', '2026-11-01', '2026-11-01'),
        'permission denied for table docs'
    );
    perform public.rls_check_expect(
        format('update public.docs set title = %L where id = %L', 'Hijacked', live_doc),
        'permission denied for table docs'
    );
    perform public.rls_check_expect(
        format('delete from public.docs where id = %L', live_doc),
        'permission denied for table docs'
    );
    perform public.rls_check_expect(
        format('insert into public.doc_assets (doc_id, name, content_type, data_base64) values (%L, %L, %L, %L)',
            live_doc, 'x.svg', 'image/svg+xml', 'PHN2Zy8+'),
        'permission denied for table doc_assets'
    );
    insert into public.doc_comments (doc_id, body) values (live_doc, 'The ladder is in the shed');
    assert (select author_id from public.doc_comments where body = 'The ladder is in the shed')
        = '00000000-0000-0000-0000-00000000000d', 'comment author is the caller';
    assert (select status from public.doc_comments where body = 'The ladder is in the shed') = 'OPEN',
        'new comment is open';
    perform public.rls_check_expect(
        format('insert into public.doc_comments (doc_id, body, status) values (%L, %L, %L)',
            live_doc, 'Done', 'RESOLVED'),
        'permission denied for table doc_comments'
    );
    perform public.rls_check_expect(
        format('update public.doc_comments set status = %L', 'RESOLVED'),
        'permission denied for table doc_comments'
    );
    perform public.rls_check_expect(
        format('insert into public.doc_comments (doc_id, body) values (%L, %L)', live_doc, ''),
        'new row for relation "doc_comments" violates check constraint "doc_comments_body_check"'
    );
    perform public.rls_check_expect(
        format('insert into public.doc_comments (doc_id, body) values (%L, %L)', deleted_doc, 'Too late'),
        'new row violates row-level security policy for table "doc_comments"'
    );
    delete from public.doc_comments where body = 'Add a photo of the gutter';
    get diagnostics affected = row_count;
    assert affected = 0, 'homie cannot delete another comment';
    insert into public.doc_tags (doc_id, tag) values (live_doc, 'leaves');
    assert (select created_by from public.doc_tags where tag = 'leaves') = '00000000-0000-0000-0000-00000000000d',
        'tag creator is the caller';
    perform public.rls_check_expect(
        format('insert into public.doc_tags (doc_id, tag) values (%L, %L)', live_doc, 'Bad Tag'),
        'new row for relation "doc_tags" violates check constraint "doc_tags_tag_check"'
    );
    perform public.rls_check_expect(
        format('insert into public.doc_tags (doc_id, tag) values (%L, %L)', deleted_doc, 'late'),
        'new row violates row-level security policy for table "doc_tags"'
    );
    insert into public.doc_tags (doc_id, tag) values (full_doc, 't10');
    insert into public.doc_tags (doc_id, tag) values (full_doc, 't1');
    assert (select count(*) from public.doc_tags where doc_id = full_doc) = 2,
        'app tag equal to a git tag does not count twice';
    perform public.rls_check_expect(
        format('insert into public.doc_tags (doc_id, tag) values (%L, %L)', full_doc, 't11'),
        'TOO_MANY_TAGS'
    );
end;
$$;

select public.rls_check_login('00000000-0000-0000-0000-00000000000e', 'emil@example.test');

do $$
declare
    affected bigint;
begin
    delete from public.doc_comments where body = 'The ladder is in the shed';
    get diagnostics affected = row_count;
    assert affected = 0, 'homie cannot delete the comment of another homie';
    delete from public.doc_comments where body = 'Add a photo of the gutter';
    get diagnostics affected = row_count;
    assert affected = 1, 'author deletes own comment';
    delete from public.doc_tags where tag = 'leaves';
    get diagnostics affected = row_count;
    assert affected = 1, 'homie removes an app tag of another homie';
end;
$$;

select public.rls_check_login('00000000-0000-0000-0000-00000000000c', 'c@example.test');

do $$
declare
    live_doc uuid := '00000000-0000-0000-0000-0000000000d1';
    affected bigint;
begin
    assert (select count(*) from public.docs) = 0, 'stranger sees no docs';
    assert (select count(*) from public.doc_assets) = 0, 'stranger sees no doc assets';
    assert (select count(*) from public.doc_tags) = 0, 'stranger sees no doc tags';
    assert (select count(*) from public.doc_comments) = 0, 'stranger sees no doc comments';
    perform public.rls_check_expect(
        format('insert into public.doc_comments (doc_id, body) values (%L, %L)', live_doc, 'Hello'),
        'new row violates row-level security policy for table "doc_comments"'
    );
    perform public.rls_check_expect(
        format('insert into public.doc_tags (doc_id, tag) values (%L, %L)', live_doc, 'spam'),
        'new row violates row-level security policy for table "doc_tags"'
    );
    delete from public.doc_tags where doc_id = live_doc;
    get diagnostics affected = row_count;
    assert affected = 0, 'stranger cannot remove tags';
end;
$$;

select public.rls_check_login('00000000-0000-0000-0000-00000000000d', 'dora@example.test');

do $$
declare
    affected bigint;
begin
    delete from public.home_members where user_id = '00000000-0000-0000-0000-00000000000e';
    get diagnostics affected = row_count;
    assert affected = 1, 'admin removes homie from the docs home';
end;
$$;

select public.rls_check_login('00000000-0000-0000-0000-00000000000e', 'emil@example.test');

do $$
begin
    assert (select count(*) from public.docs) = 0, 'former homie loses access to docs';
    assert (select count(*) from public.doc_comments) = 0, 'former homie loses access to comments';
end;
$$;

rollback;
