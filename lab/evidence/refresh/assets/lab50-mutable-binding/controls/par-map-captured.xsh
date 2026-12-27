var count = 0
let result = [1, 2] |> par-map { count += 1; . } |> collect()
print $count
