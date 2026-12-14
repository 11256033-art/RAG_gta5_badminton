-- 在 Supabase Dashboard → SQL Editor 貼上整份內容後執行（可重複執行）

create extension if not exists vector with schema extensions;

create table if not exists public.documents (
    id          bigint generated always as identity primary key,
    source      text    not null,          -- 來源檔名（相對於 docs/）
    chunk_index integer not null,          -- 該檔案中的第幾塊
    content     text    not null,
    embedding   extensions.vector(512) not null,  -- BAAI/bge-small-zh-v1.5
    created_at  timestamptz not null default now(),
    unique (source, chunk_index)
);

-- 開啟 RLS 且不建立任何 policy：anon / publishable key 無法讀寫，
-- 只有 service_role / secret key（本機腳本使用）可以存取
alter table public.documents enable row level security;

create index if not exists documents_embedding_idx
    on public.documents
    using hnsw (embedding extensions.vector_cosine_ops);

create or replace function public.match_documents(
    query_embedding extensions.vector(512),
    match_count     integer default 3
)
returns table (
    id          bigint,
    source      text,
    chunk_index integer,
    content     text,
    similarity  double precision
)
language sql
stable
set search_path = public, extensions
as $$
    select
        d.id,
        d.source,
        d.chunk_index,
        d.content,
        1 - (d.embedding <=> query_embedding) as similarity
    from public.documents as d
    order by d.embedding <=> query_embedding
    limit match_count;
$$;

-- 讓 API 立即看到新的資料表與函式
notify pgrst, 'reload schema';
