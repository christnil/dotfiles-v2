local opt = vim.opt

----- Interesting Options -----

-- Enable break indent
vim.opt.breakindent = true

-- Save undo history
vim.opt.undofile = true

-- Enable mouse
vim.opt.mouse = "a"

-- Don't show the mode, since it's already in the status line
vim.opt.showmode = false

-- You have to turn this one on :)
opt.inccommand = "split"

-- Best search settings :)
opt.smartcase = true
opt.ignorecase = true

----- Personal Preferences -----
opt.number = true
opt.relativenumber = true

opt.splitbelow = true
opt.splitright = true

opt.signcolumn = "yes"
opt.shada = { "'10", "<0", "s10", "h" }

opt.swapfile = false

-- Don't have `o` add a comment
opt.formatoptions:remove("o")

opt.wrap = true
opt.linebreak = true

-- Keep existing tabs four columns wide. Insert spaces by default.
opt.tabstop = 4
opt.shiftwidth = 2
opt.softtabstop = -1
opt.expandtab = true

-- Keep the current indentation and use brace-aware indentation as a fallback.
opt.autoindent = true
opt.cindent = true

opt.more = false

opt.foldmethod = "manual"

-- Keep signcolumn on by default
vim.opt.signcolumn = "yes"

-- Keep some context above/below the cursor
opt.scrolloff = 8

-- Decrease update time
vim.opt.updatetime = 250

-- Decrease mapped sequence wait time
-- Displays which-key popup sooner
vim.opt.timeoutlen = 300

-- Sets how neovim will display certain whitespace characters in the editor.
--  See `:help 'list'`
--  and `:help 'listchars'`
vim.opt.list = true
vim.opt.listchars = { tab = "» ", trail = "·", nbsp = "␣" }

vim.diagnostic.config({ jump = { on_jump = function(_, bufnr) vim.diagnostic.open_float({ bufnr = bufnr, scope = "cursor", focus = false }) end } })
