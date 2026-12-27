type Row = {name: Str, source: Str?, latest: Str}

pure escape(text: Str) -> Str {
  text.replace("&", with: "&amp;").replace("<", with: "&lt;").replace(">", with: "&gt;").replace("\"", with: "&quot;").replace("'", with: "&#x27;")
}

pure fragment_href(anchor: Str) -> Str {
  let hex = "0123456789ABCDEF"
  var out = "#"
  for i in range(anchor.byte_len()) {
    let b = anchor.byte_at(i) ?? 0
    if (b >= 65 and b <= 90) or (b >= 97 and b <= 122) or (b >= 48 and b <= 57) or b in [45, 46, 95, 126, 64, 47, 58] {
      out += anchor.byte_slice(i, 1)
    } else {
      out += "%" + hex.byte_slice(b / 16, 1) + hex.byte_slice(b % 16, 1)
    }
  }
  out
}

pure render_row(row: Row) -> Str {
  let source = row.source
  let anchor = if source == null { f"cargo/{row.name}" } else { f"cargo/{source}/{row.name}" }
  let note = if source == null { "Cargo" } else { f"Cargo · {source}" }
  let name_html = escape(row.name)
  let source_html = escape(source ?? "")
  let href_html = escape(fragment_href(anchor))
  let note_html = escape(note)
  let latest_html = escape(row.latest)
  f"<li data-name=\"{name_html}\" data-registry=\"cargo\" data-source=\"{source_html}\"><span class=\"row-name\"><a href=\"{href_html}\">{name_html}</a><span class=\"row-note\">{note_html}</span></span><span class=\"row-value\">{latest_html}</span></li>"
}

pure render_rows(rows: List[Row]) -> Str {
  [render_row(row) for row in rows].join("")
}

let rows: List[Row] = [
  Row(name: "Beta_crate", source: "native", latest: "1.0.0-rc.1"),
  Row(name: "a", source: "native", latest: "2.0.0+build.5"),
  Row(name: "ab", source: "native", latest: "0.0.1"),
  Row(name: "abc", source: "native", latest: "1.0.0"),
  Row(name: "alpha", source: "native", latest: "0.2.0"),
  Row(name: "gamma", source: "native", latest: "0.1.0"),
  Row(name: "serde", source: "upstream", latest: "1.0.0"),
  Row(name: "serde_json", source: "upstream", latest: "1.0.9")
]

print (render_rows(rows))
