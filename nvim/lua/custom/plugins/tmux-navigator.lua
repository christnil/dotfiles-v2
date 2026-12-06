-- <C-h/j/k/l> move between nvim splits and, at the edge, into the neighbouring tmux pane.
-- The tmux half lives in tmux/tmux.conf (the "is_vim" bindings).
return {
  {
    'christoomey/vim-tmux-navigator',
    cmd = { 'TmuxNavigateLeft', 'TmuxNavigateDown', 'TmuxNavigateUp', 'TmuxNavigateRight', 'TmuxNavigatePrevious' },
    keys = {
      { '<c-h>', '<cmd>TmuxNavigateLeft<cr>', desc = 'Window/pane left' },
      { '<c-j>', '<cmd>TmuxNavigateDown<cr>', desc = 'Window/pane down' },
      { '<c-k>', '<cmd>TmuxNavigateUp<cr>', desc = 'Window/pane up' },
      { '<c-l>', '<cmd>TmuxNavigateRight<cr>', desc = 'Window/pane right' },
    },
  },
}
