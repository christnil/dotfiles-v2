return {
  { -- Adds git related signs to the gutter, as well as utilities for managing changes
    'lewis6991/gitsigns.nvim',
    opts = {
      signs = {
        add = { text = '+' },
        change = { text = '~' },
        delete = { text = '_' },
        topdelete = { text = '‾' },
        changedelete = { text = '~' },
      },
      on_attach = function(bufnr)
        local gs = require('gitsigns')
        local function map(mode, l, r, desc)
          vim.keymap.set(mode, l, r, { buffer = bufnr, desc = desc })
        end

        -- Hunk navigation (falls back to the built-in ]c/[c in diff mode)
        map('n', ']h', function() gs.nav_hunk('next') end, 'Next git hunk')
        map('n', '[h', function() gs.nav_hunk('prev') end, 'Previous git hunk')

        -- Actions
        map('n', '<leader>hs', gs.stage_hunk, 'git [s]tage hunk')
        map('n', '<leader>hr', gs.reset_hunk, 'git [r]eset hunk')
        map('v', '<leader>hs', function() gs.stage_hunk({ vim.fn.line('.'), vim.fn.line('v') }) end, 'git [s]tage hunk')
        map('v', '<leader>hr', function() gs.reset_hunk({ vim.fn.line('.'), vim.fn.line('v') }) end, 'git [r]eset hunk')
        map('n', '<leader>hS', gs.stage_buffer, 'git [S]tage buffer')
        map('n', '<leader>hR', gs.reset_buffer, 'git [R]eset buffer')
        map('n', '<leader>hp', gs.preview_hunk, 'git [p]review hunk')
        map('n', '<leader>hi', gs.preview_hunk_inline, 'git preview hunk [i]nline')
        map('n', '<leader>hb', function() gs.blame_line({ full = true }) end, 'git [b]lame line')
        map('n', '<leader>hd', gs.diffthis, 'git [d]iff against index')
        map('n', '<leader>tb', gs.toggle_current_line_blame, '[T]oggle git line [b]lame')

        -- Text object: ih = inner hunk (e.g. dih, vih)
        map({ 'o', 'x' }, 'ih', gs.select_hunk, 'inner git hunk')
      end,
    },
  },
}
