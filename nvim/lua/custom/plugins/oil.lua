-- Edit the filesystem like a buffer: rename/move/delete by editing lines, then :w.
-- "-" opens the parent directory of the current file (and goes up again inside oil).
-- neo-tree stays on "\" for the tree view.
return {
  {
    'stevearc/oil.nvim',
    lazy = false, -- so `nvim .` opens oil instead of netrw
    dependencies = { 'nvim-tree/nvim-web-devicons' },
    keys = {
      { '-', '<cmd>Oil<cr>', desc = 'Open parent directory (oil)' },
    },
    opts = {
      default_file_explorer = true,
      view_options = { show_hidden = true },
      keymaps = {
        -- oil's defaults use <C-h>/<C-l> for split/refresh; free them for tmux-navigator
        ['<C-h>'] = false,
        ['<C-l>'] = false,
        ['<C-s>'] = { 'actions.select', opts = { vertical = true } },
        ['<C-r>'] = 'actions.refresh',
      },
    },
  },
}
