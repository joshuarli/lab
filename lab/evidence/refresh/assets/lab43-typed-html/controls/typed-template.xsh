type Model = {input: Str}
pure outcome(result: Result[Str]) -> Str {
  match result {
    Ok(text) => f"ok:{text}"
    Err(error) => error.message
  }
}
let data = Model(input: "<x> & \" '")
print (template.render("<span title=\"{{.input}}\">{{.input}}</span>", data)?)
print (template.render("<span title={{quote .input}}>{{.input}}</span>", data)?)
print (outcome(template.render("line one\n  {{.missing}}", data)))
print (outcome(template.render("{{if false}}{{unknown .input}}{{end}}", data)))
