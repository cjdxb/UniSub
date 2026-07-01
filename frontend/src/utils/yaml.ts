// Minimal YAML syntax highlighter that returns HTML. Mirrors the design prototype.
export function highlightYaml(src: string): string {
  const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  return src
    .split('\n')
    .map((line) => {
      if (/^\s*#/.test(line)) return '<span class="c">' + esc(line) + '</span>'
      const m = line.match(/^(\s*-?\s*)([\w-]+)(:)(.*)$/)
      if (m) {
        const val = m[4]
        let valHtml: string
        if (/^\s*$/.test(val)) valHtml = ''
        else if (/^\s*-?\s*\d+(\.\d+)?\s*$/.test(val)) valHtml = '<span class="n">' + esc(val) + '</span>'
        else if (/^\s*(true|false)\s*$/.test(val)) valHtml = '<span class="n">' + esc(val) + '</span>'
        else valHtml = '<span class="s">' + esc(val) + '</span>'
        return m[1] + '<span class="k">' + esc(m[2]) + '</span><span class="d">' + m[3] + '</span>' + valHtml
      }
      const li = line.match(/^(\s*-\s+)(.*)$/)
      if (li) return li[1] + '<span class="s">' + esc(li[2]) + '</span>'
      return esc(line)
    })
    .join('\n')
}
