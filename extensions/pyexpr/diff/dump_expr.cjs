/** Evaluate expressions with expr-eval and dump the results. */
const fs = require('node:fs')
const { Parser } = require('../../../dist/bundle.js')

const file = process.argv[2]
const pairs = JSON.parse(fs.readFileSync(file, 'utf8'))

const results = pairs.map(([expr, vars]) => {
  try {
    return { expr, ok: true, value: Parser.evaluate(expr, vars) }
  } catch (error) {
    return { expr, ok: false, error: String(error) }
  }
})

console.log(JSON.stringify(results))
