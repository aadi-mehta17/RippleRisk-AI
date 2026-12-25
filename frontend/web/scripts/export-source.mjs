import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { zipSync } from 'fflate'

// An allowlist keeps platform state, Git history, builds and local secrets out of the archive.
const roots = [
  '.env.example', '.gitignore', '.mise.toml', 'README.md', 'index.html', 'package.json',
  'pnpm-lock.yaml', 'tsconfig.json', 'vite.config.ts', 'src', 'public', 'scripts', 'tests',
]
const archive = {}
async function include(path) {
  if (path !== '.env.example' && path.split('/').some(part => part.startsWith('.env'))) return
  const info = await readdir(path, { withFileTypes: true }).catch(error => {
    if (error.code !== 'ENOTDIR') throw error
    return null
  })
  if (info) {
    for (const entry of info.sort((a, b) => a.name.localeCompare(b.name))) {
      if (!entry.name.startsWith('.') && !entry.isSymbolicLink()) await include(`${path}/${entry.name}`)
    }
  } else {
    archive[`ripplerisk-ai/${path}`] = [await readFile(path), { level: /\.(png|woff2)$/.test(path) ? 0 : 6 }]
  }
}
for (const path of roots) await include(path)
await mkdir('build', { recursive: true })
const target = join('build', 'ripplerisk-ai-source.zip')
await writeFile(target, zipSync(archive))
console.log(`Wrote ${target} (${Object.keys(archive).length} files)`)
