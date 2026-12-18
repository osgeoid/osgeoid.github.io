--[[
Older / newer post links at the bottom of every blog post, run at render time.

Applies only to en/blog/<post>/index.qmd and id/blog/<post>/index.qmd. It reads the front
matter of the other posts in the same language folder, leaves out drafts (`draft: true`, which
the site does not publish), sorts them by `date` and then by folder name (the order of the Blog
list, oldest first), and appends a <nav class="post-nav"> with links to the older post, the Blog
list and the newer post. Styles: "Post navigation" in assets/css/custom.scss.

Each post is rendered on its own, so a new post only shows up as "newer" on the post before it
after a full render, which the GitHub build always does.
]]

local LABELS = {
  en = { nav = "More posts", older = "Older post", newer = "Newer post", all = "All posts" },
  id = { nav = "Tulisan lain", older = "Tulisan sebelumnya", newer = "Tulisan berikutnya", all = "Semua tulisan" },
}

local function norm(p)
  return (p:gsub("\\", "/"))
end

local function escape(s)
  return (s:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;"):gsub('"', "&quot;"))
end

-- title, date and draft from a post's YAML front matter, or nil when the file has none.
local function read_post(path)
  local f = io.open(path, "r")
  if not f then return nil end
  local text = f:read("*a")
  f:close()
  local header = text:match("^%-%-%-\r?\n(.-)\r?\n%-%-%-")
  if not header then return nil end
  header = "\n" .. header
  local function field(key)
    local v = header:match("\n" .. key .. ":%s*([^\r\n]+)")
    if not v then return nil end
    v = v:gsub("%s+#.*$", ""):gsub("%s+$", "")
    local q = v:sub(1, 1)
    if (q == '"' or q == "'") and v:sub(-1) == q then
      v = v:sub(2, -2)
      if q == '"' then v = v:gsub('\\"', '"') else v = v:gsub("''", "'") end
    end
    return v
  end
  return { title = field("title"), date = field("date") or "", draft = field("draft") == "true" }
end

function Pandoc(doc)
  if not quarto.doc.is_format("html") then return doc end
  local proj = norm(quarto.project.directory or "")
  local input = norm(quarto.doc.input_file or "")
  if proj == "" or input:sub(1, #proj) ~= proj then return doc end
  local lang, slug = input:sub(#proj + 2):match("^(%a%a)/blog/([^/]+)/index%.qmd$")
  if not lang or not LABELS[lang] then return doc end

  local posts = {}
  for _, name in ipairs(pandoc.system.list_directory(proj .. "/" .. lang .. "/blog")) do
    local p = read_post(proj .. "/" .. lang .. "/blog/" .. name .. "/index.qmd")
    if p and p.title and not p.draft then
      p.slug = name
      table.insert(posts, p)
    end
  end
  table.sort(posts, function(a, b)
    if a.date ~= b.date then return a.date < b.date end
    return a.slug < b.slug
  end)

  local here
  for i, p in ipairs(posts) do
    if p.slug == slug then here = i end
  end
  if not here then return doc end                 -- a draft: nothing links to it, it links to nothing

  local t = LABELS[lang]
  local function link(p, class, label)
    if not p then return '<span class="' .. class .. ' post-nav-empty"></span>' end
    return '<a class="' .. class .. '" href="../' .. p.slug .. '/index.html">'
      .. '<span class="post-nav-label">' .. label .. '</span>'
      .. '<span class="post-nav-title">' .. escape(p.title) .. '</span></a>'
  end
  local html = '<nav class="post-nav" aria-label="' .. t.nav .. '">'
    .. link(posts[here - 1], "post-nav-older", "&larr; " .. t.older)
    .. '<a class="post-nav-all" href="../index.html">' .. t.all .. '</a>'
    .. link(posts[here + 1], "post-nav-newer", t.newer .. " &rarr;")
    .. '</nav>'
  doc.blocks:insert(pandoc.RawBlock("html", html))
  return doc
end
