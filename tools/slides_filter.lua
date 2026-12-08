-- slides.md の印を beamer の記法に変える pandoc のフィルタ．slides.py が呼ぶ
-- 記入形式は ../slides/README.md．体裁（大きさ・色）は slides_style.tex で定め，ここには書かない
--
-- ::: todo            PDF に出さない．箇条書きの途中にあった時は，前後の箇条書きを 1 つに繋ぐ
-- <!-- ... -->        PDF に出さない
-- ::: center          \begin{slcenter} ... \end{slcenter}
-- ::: note            \begin{slnote} ... \end{slnote}
-- [文字]{.red|.blue}   \slred{...}，\slblue{...}
-- <br>               行の途中の改行（題・本文・囲みの中のどこでも）
-- frontmatter の place  表紙の所属（institute）
-- ## 見出し            直後に \typeout{@@slide N} を足す（slides.py がログの溢れをスライドに対応させる）

local function latex_block(s) return pandoc.RawBlock('latex', s) end
local function latex_inline(s) return pandoc.RawInline('latex', s) end

-- 1. todo とコメントを落とす
local function drop_hidden(blocks)
  local out = pandoc.List()
  local todo_gap = false  -- 直前に todo を落としたか
  for _, b in ipairs(blocks) do
    if b.t == 'Div' and b.classes:includes('todo') then
      todo_gap = true
    elseif b.t == 'RawBlock' and b.format == 'html' then
      -- コメント．何も出さない
    else
      local prev = out[#out]
      if todo_gap and b.t == 'BulletList' and prev and prev.t == 'BulletList' then
        for _, item in ipairs(b.content) do prev.content:insert(item) end
      else
        out:insert(b)
      end
      todo_gap = false
    end
  end
  return out
end

-- 2. 囲みと色
local function wrap_div(el, env)
  local out = pandoc.List({ latex_block('\\begin{' .. env .. '}') })
  out:extend(el.content)
  out:insert(latex_block('\\end{' .. env .. '}'))
  return out
end

local function convert_div(el)
  if el.classes:includes('center') then return wrap_div(el, 'slcenter') end
  if el.classes:includes('note') then return wrap_div(el, 'slnote') end
  -- columns・column は pandoc が beamer の段組みにする．他は中身をそのまま出す
end

local function convert_span(el)
  for _, c in ipairs({ 'red', 'blue' }) do
    if el.classes:includes(c) then
      local out = pandoc.List({ latex_inline('\\sl' .. c .. '{') })
      out:extend(el.content)
      out:insert(latex_inline('}'))
      return out
    end
  end
end

local function convert_br(el)
  if el.format == 'html' and el.text:lower():match('^<br%s*/?>$') then return pandoc.LineBreak() end
end

-- 3. 表紙と，スライドの番号の印
local function set_meta(meta)
  if meta.place and not meta.institute then meta.institute = meta.place end
  return meta
end

local function mark_slides(doc)
  local out = pandoc.List()
  local n = 0
  for _, b in ipairs(doc.blocks) do
    out:insert(b)
    if b.t == 'Header' and b.level == 2 then
      n = n + 1
      out:insert(latex_block('\\typeout{@@slide ' .. n .. '}'))
    end
  end
  doc.blocks = out
  return doc
end

return {
  { Blocks = drop_hidden },
  { Div = convert_div, Span = convert_span, RawInline = convert_br },
  { Meta = set_meta, Pandoc = mark_slides },
}
