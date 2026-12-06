return {
  {
    'folke/tokyonight.nvim',
    priority = 1000, -- Load the colorscheme before the other start plugins.
    init = function()
      local function apply(theme)
        vim.cmd.colorscheme(theme)
        vim.cmd.hi 'Comment gui=none'
      end

      if vim.fn.has('macunix') == 0 then
        apply('tokyonight-night')
        return
      end

      local appearance_cmd = { '/usr/bin/defaults', 'read', '-g', 'AppleInterfaceStyle' }
      local current_theme
      local function update(result)
        -- macOS omits AppleInterfaceStyle in light mode.
        local theme = vim.trim(result.stdout or '') == 'Dark' and 'tokyonight-night' or 'tokyonight-day'
        if theme ~= current_theme then
          apply(theme)
          current_theme = theme
        end
      end

      update(vim.system(appearance_cmd, { text = true }):wait())
      vim.fn.timer_start(30000, function()
        vim.system(appearance_cmd, { text = true }, vim.schedule_wrap(update))
      end, { ['repeat'] = -1 })
    end,
  },
}