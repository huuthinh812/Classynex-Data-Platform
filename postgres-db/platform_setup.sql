create or replace function platform_setup_runner()
returns void
language plpgsql
as $$
declare
    category_list text[] := array['Python','Java','C','Go','Rust','Ruby','PHP','Scala','R','SQL'];
    i text;

    category_ret_uid text;
    category_ret_uid_list jsonb := '{}'::jsonb;

    users_ret_uid text;
    users_ret_username text;
    users_ret_uid_list jsonb := '{}'::jsonb;

    course_ret_uid text;
    course_ret_code text;
    course_ret_uid_list jsonb := '{}'::jsonb;

    levels text[] := array['beginner','intermediate','advanced'];
    chosen_level text;
    level_idx int;
    price_val int;

    suffixes text[] := array['alpha','beta','gamma','delta','omega','prime','core','plus','max','pro'];
    suffix_idx int;
    chosen_suffix text;

    course_count int;
    course_seq int;
    start_date date;
    end_date date;

    lesson_uid text;
    exam_uid text;
begin

    foreach i in array category_list loop
        insert into category (uid, title, code, description, create_date)
        values (uuid_generate_v4()::text, i, lower(i), 'This is ' || i || ' Category.', now())
        returning uid into category_ret_uid;
        category_ret_uid_list :=
            coalesce(category_ret_uid_list, '{}'::jsonb)
            || jsonb_build_object(i, category_ret_uid);
    end loop;

    foreach i in array category_list loop
        users_ret_username := lower(i) || '_instructor';
        insert into users (uid, first_name, last_name, email, username, password, role, create_date)
        values (
            uuid_generate_v4()::text,
            initcap(i) || 'Instructor',
            initcap(i) || 'Instructor',
            lower(i) || '_instructor@example.com',
            users_ret_username,
            ('pass_' || substr(md5(random()::text),1,8)),
            'instructor',
            now()
        )
        returning uid, username into users_ret_uid, users_ret_username;
        users_ret_uid_list :=
            coalesce(users_ret_uid_list, '{}'::jsonb)
            || jsonb_build_object(users_ret_username, users_ret_uid);
    end loop;

    foreach i in array category_list loop
        course_count := (floor(random()*10) + 1)::int;
        course_seq := 1;

        for _c in 1..course_count loop
            suffix_idx := (floor(random() * array_length(suffixes,1)) + 1)::int;
            chosen_suffix := suffixes[suffix_idx];

            level_idx := (floor(random() * array_length(levels,1)) + 1)::int;
            chosen_level := levels[level_idx];

            price_val := case chosen_level
                            when 'beginner' then 500
                            when 'intermediate' then 1000
                            when 'advanced' then 1500
                         else 1000 end;

            start_date := (date '2025-01-01' + (floor(random()*29))::int);
            end_date := start_date + ((10 + floor(random()*111))::int);

            course_ret_code := lower(i) || '-course-' || chosen_suffix || '-' || course_seq;

            insert into course (
                uid,
                instructor_uid,
                category_uid,
                title,
                code,
                description,
                level,
                price,
                status,
                start_date,
                end_date,
                create_date
            )
            values (
                uuid_generate_v4()::text,
                users_ret_uid_list ->> (lower(i) || '_instructor'),
                category_ret_uid_list ->> i,
                i || ' Course (' || chosen_suffix || ' ' || course_seq || ')',
                course_ret_code,
                'This is ' || i || ' Course (' || chosen_suffix || ' ' || course_seq || ')',
                chosen_level::course_level,
                price_val,
                'published',
                start_date,
                end_date,
                now()
            )
            returning uid, code into course_ret_uid, course_ret_code;

            course_ret_uid_list :=
                coalesce(course_ret_uid_list, '{}'::jsonb)
                || jsonb_build_object(course_ret_code, course_ret_uid);

            course_seq := course_seq + 1;
        end loop;
    end loop;

    for course_ret_code, course_ret_uid in
      select key, value::text from jsonb_each_text(course_ret_uid_list)
    loop
        for i in 1..5 loop
            insert into lesson (
                uid,
                course_uid,
                title,
                description,
                content_url,
                duration_seconds,
                status,
                start_date,
                create_date
            )
            values (
                uuid_generate_v4()::text,
                course_ret_uid,
                'Lesson ' || i,
                'Auto-generated lesson ' || i,
                'https://example.com/' || course_ret_code || '/lesson/' || i,
                (300 + (floor(random()*3300))::int),
                'active',
                now() + (i - 1) * interval '1 day',
                now()
            )
            returning uid into lesson_uid;
        end loop;
    end loop;

    for course_ret_code, course_ret_uid in
      select key, value::text from jsonb_each_text(course_ret_uid_list)
    loop
        for i in 1..2 loop
            insert into exam (
                uid,
                course_uid,
                title,
                description,
                passing_score,
                content_url,
                start_date,
                dead_line,
                create_date
            )
            values (
                uuid_generate_v4()::text,
                course_ret_uid,
                'Exam ' || i,
                'Auto-generated exam ' || i,
                (40 + (floor(random()*51))::int),
                'https://example.com/' || course_ret_code || '/exam/' || i,
                now(),
                now() + ((5 + (floor(random()*11))::int) * interval '1 day'),
                now()
            )
            returning uid into exam_uid;
        end loop;
    end loop;

end;
$$;

SELECT platform_setup_runner();
