let row = {items: [1, 2], label: "x"}
let retained = row
row.items[0] += 5
print ${row.items[0]} ${retained.items[0]}
