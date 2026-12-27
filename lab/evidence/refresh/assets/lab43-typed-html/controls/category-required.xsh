nominal type EscapedText = {encoded: Str}
nominal type QuotedAttr = {encoded: Str}
pure text(value: Str) -> EscapedText {
  EscapedText(encoded: value.replace("&", with: "&amp;").replace("<", with: "&lt;").replace(">", with: "&gt;").replace("\"", with: "&quot;").replace("'", with: "&#x27;"))
}
pure attr(value: Str) -> QuotedAttr {
  QuotedAttr(encoded: text(value).encoded)
}
pure element(label: EscapedText, title: QuotedAttr) -> Str {
  f"<span title=\"{title.encoded}\">{label.encoded}</span>"
}
let raw: Any = {encoded: "<x>"}
print (element(raw.require(EscapedText)?, attr("\"&")))
