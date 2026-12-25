export type ReportSheet = { title: string; rows: (string | number)[][] }

function save(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

const xml = (value: string) => value.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' })[ch]!)
const spreadsheet = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
const relationships = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
const packageRels = 'http://schemas.openxmlformats.org/package/2006/relationships'
const header = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'

export async function exportReport(format: 'PDF' | 'CSV' | 'Excel', sheets: ReportSheet[], filename: string) {
  if (format === 'CSV') {
    const cell = (value: string | number) => typeof value === 'number' ? String(value) : `"${(/^[\s\uFEFF]*[=+\-@]|^[\t\r\n]/.test(value) ? "'" + value : value).replaceAll('"', '""')}"`
    // A single rectangular CSV, with section names for summaries, holdings and scenario evidence.
    const width = Math.max(...sheets.flatMap(sheet => sheet.rows.map(row => row.length)))
    const csv = [['Section', ...Array.from({ length: width }, (_, i) => `Field ${i + 1}`)], ...sheets.flatMap(s => s.rows.map(row => [s.title, ...row, ...Array(width - row.length).fill('')]))].map(row => row.map(cell).join(',')).join('\r\n')
    save(new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' }), `${filename}.csv`)
    return
  }
  if (format === 'Excel') {
    const { zipSync, strToU8 } = await import('fflate')
    const entries: Record<string, string> = {
      '[Content_Types].xml': `<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>${sheets.map((_, i) => `<Override PartName="/xl/worksheets/sheet${i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`).join('')}</Types>`,
      '_rels/.rels': `<Relationships xmlns="${packageRels}"><Relationship Id="rId1" Type="${relationships}/officeDocument" Target="xl/workbook.xml"/></Relationships>`,
      'xl/workbook.xml': `<workbook xmlns="${spreadsheet}" xmlns:r="${relationships}"><sheets>${sheets.map(({ title }, i) => `<sheet name="${xml(title)}" sheetId="${i + 1}" r:id="rId${i + 1}"/>`).join('')}</sheets></workbook>`,
      'xl/_rels/workbook.xml.rels': `<Relationships xmlns="${packageRels}">${sheets.map((_, i) => `<Relationship Id="rId${i + 1}" Type="${relationships}/worksheet" Target="worksheets/sheet${i + 1}.xml"/>`).join('')}</Relationships>`,
    }
    sheets.forEach(({ rows }, i) => {
      entries[`xl/worksheets/sheet${i + 1}.xml`] = `<worksheet xmlns="${spreadsheet}"><cols>${Array.from({ length: Math.max(...rows.map(r => r.length)) }, (_, c) => `<col min="${c + 1}" max="${c + 1}" width="${Math.min(72, Math.max(14, ...rows.map(r => String(r[c] ?? '').length + 2)))}" customWidth="1"/>`).join('')}</cols><sheetData>${rows.map((row, j) => `<row r="${j + 1}">${row.map((value, k) => {
        const ref = `${String.fromCharCode(65 + k)}${j + 1}`
        return typeof value === 'number' ? `<c r="${ref}"><v>${value}</v></c>` : `<c r="${ref}" t="inlineStr"><is><t xml:space="preserve">${xml(value)}</t></is></c>`
      }).join('')}</row>`).join('')}</sheetData></worksheet>`
    })
    const bytes = zipSync(Object.fromEntries(Object.entries(entries).map(([path, content]) => [path, strToU8(header + content)])))
    const buffer = new ArrayBuffer(bytes.byteLength)
    new Uint8Array(buffer).set(bytes)
    save(new Blob([buffer], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }), `${filename}.xlsx`)
    return
  }
  const { jsPDF } = await import('jspdf')
  const doc = new jsPDF({ unit: 'pt', format: 'a4' })
  doc.setProperties({ title: 'RippleRisk AI — Portfolio Risk Report' })
  const x = 42, width = doc.internal.pageSize.getWidth() - 2 * x, height = doc.internal.pageSize.getHeight()
  let y = 48
  function write(text: string, size = 11, bold = false) {
    doc.setFont('helvetica', bold ? 'bold' : 'normal')
    doc.setFontSize(size)
    doc.setTextColor(bold ? '#1f5f7a' : '#102a3a')
    const lines: string[] = doc.splitTextToSize(text.replaceAll('₹', 'INR ').replace(/[–—]/g, '-').replace(/→/g, ' to ').replace(/−/g, '-'), width)
    for (const line of lines) {
      if (y > height - 54) { doc.addPage(); y = 48 }
      doc.text(line, x, y)
      y += size * 1.4
    }
    y += 4
  }
  write('RippleRisk AI', 12, true)
  write('Portfolio risk report', 24, true)
  for (const { title, rows } of sheets) {
    if (y > height - 100) { doc.addPage(); y = 48 }
    y += 10
    write(title, 15, true)
    const [heading, ...data] = rows
    for (const row of data) write(title === 'Summary' ? `${row[0]}: ${row[1]}` : row.map((value, i) => `${heading[i]}: ${value}`).join('  |  '))
  }
  const total = doc.getNumberOfPages()
  for (let i = 1; i <= total; i++) {
    doc.setPage(i); doc.setFontSize(10); doc.setTextColor('#486371')
    doc.text(`Fictional data. Not investment advice.  |  ${i} / ${total}`, x, height - 26)
  }
  doc.save(`${filename}.pdf`)
}
