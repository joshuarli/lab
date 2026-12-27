type Recorded = {name: Str, sha256: Str}
let upstream = [
  Recorded(name: "LICENCE", sha256: "cebc084d54e6dd99e53292ddb4bc1cdb63d9bfcd9ce438fe3aa6eb106d79e2ea"),
  Recorded(name: "AUTHORS", sha256: "c8f7169899a446b3038c3281a526766908aa7d50e349fafdd7cb17e370a96298"),
  Recorded(name: "package.json", sha256: "9fa9a3605ed7249e986da3f23bad832a629928bad719cf2146ea8c8ab9ca5180"),
  Recorded(name: "tsconfig.json", sha256: "089106f8dc386c11bce1d87cae9cfcd850818348368e3f05b48408fb22960bd4"),
  Recorded(name: "src/constants.ts", sha256: "d24320e4ac82f34c133112e31da7545a87e0d87d6a60feb33dd7702bdc8464d6"),
  Recorded(name: "src/index.ts", sha256: "e9d763bea244d0470195fe0990fdd3a4af92906c5dd0123794affb6c77e8004c"),
  Recorded(name: "src/internal.ts", sha256: "c92dfcd694609392be820b0a0ad065bcf51c60450adc02434551ce690085801e"),
  Recorded(name: "src/restoreAll.ts", sha256: "66545000ae7907657f282e75c00e9bc197189c138a91ed97a9fbd1a6a8f72715"),
  Recorded(name: "src/spy.ts", sha256: "5270ba24c1ed7426743d6e309926c26014cf73e30bf2b954b4b62be77dae9eb7"),
  Recorded(name: "src/spyOn.ts", sha256: "69854800be0de8d4c3049ba473644414f430b85bf3c0f238aaa792827bb42e9f"),
  Recorded(name: "src/utils.ts", sha256: "5bb79ea92c648ff8800257368a0ad51028517c5123635412acd119159e4b07f9"),
  Recorded(name: "test/class.test.ts", sha256: "ff7e7805022121199681f8d7f46e6554049dcc67bbabe96ccd3d7df093a38a83"),
  Recorded(name: "test/index.test.ts", sha256: "1f9fdce31e9a412eccf0f1989f63286b168222528446c1615805416e4820fb04"),
  Recorded(name: "test/mod/mod.test.ts", sha256: "bfddec59ac5db50114fe1746b89ca780d7c1d6b6bb8ab3b76cb7244caf977b63"),
  Recorded(name: "test/mod/mod.ts", sha256: "602616bf02947af886edff48a8c48b52b7fb032f57d20dd10664a30bdb71c6bd"),
  Recorded(name: "test/mod/other.ts", sha256: "35e5d06256c317eb11c86f52d8b97812910e579b0bbf95988201d7a17f176345"),
]
let tsc_emit = [
  Recorded(name: "src/constants.js", sha256: "da4278edfc89d025664c4a5313e368c5b4b31de1fec8ec2f144df4b45043499b"),
  Recorded(name: "src/index.js", sha256: "2253aa7c6eb8d093d0b0496ca8a24ad322f229963e93a6d28e3c14066441a181"),
  Recorded(name: "src/internal.js", sha256: "61209b3ec62b8fb568157d9e68ce3c216e7bc871bb381aca1993eeff1afc3ddc"),
  Recorded(name: "src/restoreAll.js", sha256: "d8857a08f92bea85251b7af681e90a4233492965280b7dd11478882dd7829e71"),
  Recorded(name: "src/spy.js", sha256: "7133fef5f8d19d58415cbda0158d67e7f5213f9181d885952e6c61b5e73a20ee"),
  Recorded(name: "src/spyOn.js", sha256: "84d7006e070459b8f93860b5077283537e5abb31249b3cfa1cacca1f0d5e3b58"),
  Recorded(name: "src/utils.js", sha256: "cd7b87b3f3b7314aed38be58a6d78a88969db52b6edffc39db35827823d93763"),
  Recorded(name: "test/class.test.js", sha256: "3852f66c425f474aa02fcc0e171fdd47fdc32e5a9df17693ebf516fbdb774ce4"),
  Recorded(name: "test/index.test.js", sha256: "ee76e50a077356f68436e8f5ab3dfa2ea7ab293883aea2af3d7c9d73a931e68a"),
  Recorded(name: "test/mod/mod.js", sha256: "238d314b10c8b76f38eff620f0239769898fca0cb56616a778dd1ed8a853c863"),
  Recorded(name: "test/mod/mod.test.js", sha256: "f96dfa6b00641d003401173fe3819820e2e5f2a762a7f79bea59531f16876b81"),
  Recorded(name: "test/mod/other.js", sha256: "90a29b0fab3de4b3596cec532d393434e75a66af4764b04c84ea08b34c42e9ea"),
]
const sources = ["src/index.ts", "src/constants.ts", "src/internal.ts", "src/restoreAll.ts", "src/spy.ts", "src/spyOn.ts", "src/utils.ts", "test/class.test.ts", "test/index.test.ts", "test/mod/mod.test.ts", "test/mod/mod.ts", "test/mod/other.ts"]
for file in upstream {
  guard hash.sha256(fp"tests/external/tinyspy/{file.name}")?.hex() == file.sha256 else {
    print f"{file.name}: differs from the recorded Tinyspy 3.0.2 file"
    exit 1
  }
}
for file in tsc_emit {
  guard hash.sha256(fp"dev/external/tinyspy-upstream/tsc-emit/{file.name}")?.hex() == file.sha256 else {
    print f"{file.name}: differs from the recorded tsc 7.1.2 emit"
    exit 1
  }
}
guard args.len() in [1, 2] else { exit 2 }
exit 2 when args.len() == 2 and args[1] != "index-only"
let package = fp"{args[0]}"
pure tokens(text: Str) -> Str {
  let without_blocks = rx"/\*[\s\S]*?\*/".replace(text, with: "")
  let without_lines = rx"//[^\n]*".replace(without_blocks, with: "")
  let without_space = rx"\s+".replace(without_lines, with: "")
  let double = without_space.replace(".js\"", with: "\"")
  double.replace(".js'", with: "'")
}

var seen = 0
for file in tsc_emit {
  continue when args.len() == 2 and file.name != "test/index.test.js"
  let ours = fp"{package}/{file.name}"
  guard tokens(ours.read_text()?) == tokens(fp"dev/external/tinyspy-upstream/tsc-emit/{file.name}".read_text()?) else {
    print f"{file.name}: differs from the recorded tsc 7.1.2 emit in its tokens"
    exit 1
  }
  print f"{file.name} {hash.sha256(ours)?.hex()}"
  seen += 1
}
assert seen == (if args.len() == 2 { 1 } else { 12 })
print f"transpile: {seen} files matched recorded tsc 7.1.2 normalized text"
