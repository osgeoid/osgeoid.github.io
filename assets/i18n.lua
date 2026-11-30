--[[
Language pairing for osgeo.id, run on every page at render time.

English pages live under en/, Indonesian pages under id/, at mirrored paths.
Pages outside both folders (the root index.qmd language redirect) are skipped.
For each page this filter works out its counterpart in the other language:

  1. If the front matter has `translation: <path to .qmd>` (relative to the
     project root), that file is the counterpart. It must exist and must point
     back with its own `translation:` key, or the render stops with an error.
     Posts need this, because each language uses its own slug.
  2. Otherwise the mirrored path is tried: en/about/osgeoid.qmd <-> id/about/osgeoid.qmd.
  3. If neither exists, the page has no counterpart. The language toggle then
     goes to the other language's section index (posts -> blog, learn/x ->
     learn/tutorials) or, failing that, its home page.

The result is written into the page head:

  <link rel="alternate" hreflang="..."> for search engines (only when a real
  counterpart exists), and <meta name="osgeoid:translation"> or
  <meta name="osgeoid:fallback"> holding a relative link, which
  assets/html/lang-switcher.html reads to set the EN/ID toggle in the navbar.

The absolute base URL for hreflang comes from `osgeoid.site-url` in
_quarto.yml (keep it equal to website.site-url).
]]

-- Stop the render. Quarto only logs a plain error() from a filter and carries
-- on with exit code 0, which is easy to miss; exiting makes the render fail.
local function fail(msg)
  quarto.log.error(msg)
  os.exit(1)
end

local function norm(p)
  return (p:gsub("\\", "/"))
end

local function exists(path)
  local f = io.open(path, "r")
  if f then
    f:close()
    return true
  end
  return false
end

local function to_html(qmd)
  return (qmd:gsub("%.qmd$", ".html"):gsub("%.ipynb$", ".html"):gsub("%.md$", ".html"))
end

-- Read the `translation:` value from another file's YAML front matter.
local function declared_translation(path)
  local f = io.open(path, "r")
  if not f then return nil end
  local text = f:read("*a")
  f:close()
  local header = text:match("^%-%-%-\r?\n(.-)\r?\n%-%-%-")
  if not header then return nil end
  local value = header:match("\ntranslation:%s*([^\r\n]+)") or header:match("^translation:%s*([^\r\n]+)")
  if not value then return nil end
  value = value:gsub("^[\"']", ""):gsub("[\"']%s*$", ""):gsub("%s+$", ""):gsub("^/", "")
  return value
end

-- Section indexes used as the fallback target when a page has no counterpart.
local section_index = {
  posts = "blog.qmd",
  learn = "learn/tutorials.qmd",
  about = "about/osgeoid.qmd",
}

function Meta(meta)
  local proj = norm(quarto.project.directory or "")
  local input = norm(quarto.doc.input_file or "")
  if proj == "" or input == "" or input:sub(1, #proj) ~= proj then
    return meta
  end

  local rel = input:sub(#proj + 2)            -- e.g. "id/about.qmd"
  local this_lang = rel:match("^(en)/") or rel:match("^(id)/")
  if not this_lang then
    return meta                                 -- e.g. the root redirect page
  end
  local is_id = this_lang == "id"
  local base = rel:sub(4)                      -- path without the en/ or id/ prefix
  local other_lang = is_id and "en" or "id"
  local other_prefix = other_lang .. "/"
  local offset = quarto.project.offset or "."

  local target = nil

  if meta.translation then
    local declared = pandoc.utils.stringify(meta.translation):gsub("^/", "")
    if declared:sub(1, 3) ~= other_prefix then
      fail("[i18n] " .. rel .. ": translation '" .. declared ..
            "' must be under " .. other_prefix .. " (English pages live under en/, Indonesian under id/).")
    end
    if not exists(proj .. "/" .. declared) then
      fail("[i18n] " .. rel .. ": translation '" .. declared .. "' does not exist.")
    end
    local back = declared_translation(proj .. "/" .. declared)
    if back ~= rel then
      fail("[i18n] " .. rel .. " declares translation '" .. declared ..
            "', but that file does not point back (it has translation: " ..
            tostring(back) .. "). Add `translation: " .. rel .. "` to it.")
    end
    target = declared
  else
    local mirror = other_prefix .. base
    if exists(proj .. "/" .. mirror) then
      target = mirror
    end
  end

  local site = ""
  if meta.osgeoid and meta.osgeoid["site-url"] then
    site = pandoc.utils.stringify(meta.osgeoid["site-url"]):gsub("/*$", "/")
  end

  local head = {}
  if target then
    local href = offset .. "/" .. to_html(target)
    table.insert(head, '<meta name="osgeoid:translation" content="' .. href .. '">')
    if site ~= "" then
      local self_url = site .. to_html(rel)
      local other_url = site .. to_html(target)
      local en_url = is_id and other_url or self_url
      table.insert(head, '<link rel="alternate" hreflang="' .. this_lang .. '" href="' .. self_url .. '">')
      table.insert(head, '<link rel="alternate" hreflang="' .. other_lang .. '" href="' .. other_url .. '">')
      table.insert(head, '<link rel="alternate" hreflang="x-default" href="' .. en_url .. '">')
    end
  else
    local section = base:match("^([^/]+)/")
    local candidates = {}
    if section then
      if section_index[section] then
        table.insert(candidates, other_prefix .. section_index[section])
      end
      table.insert(candidates, other_prefix .. section .. "/index.qmd")
      table.insert(candidates, other_prefix .. section .. ".qmd")
    end
    table.insert(candidates, other_prefix .. "index.qmd")
    for _, c in ipairs(candidates) do
      if exists(proj .. "/" .. c) then
        table.insert(head, '<meta name="osgeoid:fallback" content="' .. offset .. "/" .. to_html(c) .. '">')
        break
      end
    end
  end

  if #head > 0 then
    quarto.doc.include_text("in-header", table.concat(head, "\n"))
  end
  return meta
end
