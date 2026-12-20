// Breaks every shared warning but max-lines, which check_rules.sh tests on a generated file.
// check_rules.sh expects ESLint to report every warning rule below.
export function longFunction(count: number): number {
  // max-lines-per-function: over 30 lines
  let total = count;
  total += 1;
  total += 2;
  total += 3;
  total += 4;
  total += 5;
  total += 6;
  total += 7;
  total += 8;
  total += 9;
  total += 10;
  total += 11;
  total += 12;
  total += 13;
  total += 14;
  total += 15;
  total += 16;
  total += 17;
  total += 18;
  total += 19;
  total += 20;
  total += 21;
  total += 22;
  total += 23;
  total += 24;
  total += 25;
  total += 26;
  total += 27;
  total += 28;
  return total;
}

export function bannedName(): number {
  const data = 1;
  // twelveword/banned-name, above
  return data;
}

export function strayOutput(): void {
  console.log("done");
  // no-console, above
}
