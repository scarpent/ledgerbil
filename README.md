ledgerbil
=========

A rodent-like program for working with ledger-cli journals.

Some of ledgerbil's features:

  * Automate the entry of recurring transactions via a [scheduler](#schedule).
  * Interactively [reconcile](#reconcile-acct) accounts.
  * [Sort](#sort) a file by transaction date.
  * Display balances or net worth by year or month in a [grid](#grid) format.
  * Display [investments](#investments-or-inv) with dollar and share amounts side by side.

Hi! I'm a personal finance enthusiast. I've used Ledger since 2013:

http://www.ledger-cli.org/

It's strictly a reporting tool. From the web site: "Ledger never creates
or modifies your data. Your entries are kept in a text file that you
maintain, and you can rest assured, no automated tool will ever change
that data."

That is, no automated tool within the ledger program itself. But you can
create or find tools to help with various data entry and reconciliation
chores, or to report on your data in ways not supported by ledger.

There's a whole galaxy of tools for working with ledger or ledger-like
programs and their data, which you can learn about at:

https://plaintextaccounting.org/

## Ledger Data Entry

At a minimum, all you really need is a text editor for data entry. I'm
using VSCode for my journal, and with the [syntax highlighting files 
included in this repo](/syntax), I find it pleasant to work with and 
look upon:

![ledger file with syntax highlighting](docs/images/ledger-syntax-highlighting-0.png)

Once you have data created, you can do about one million things with
ledger all by itself.

## Why yet another tool? Why ledgerbil?

I had my own ideas for features, and it's fun to have a project to work
on. Note that I'm no longer developing this version of ledgerbil, but I
hope there are some good ideas in here that people may want to use.

Let's look at a few examples of reporting options before moving on
to a deeper dive...

A grid report:

![grid report example](docs/images/grid-report.png)

```
          2017          2018         Total
       $ 34.63       $ 57.40       $ 92.03  expenses: food: groceries
        $ 0.00       $ 42.17       $ 42.17  expenses: food: dining out
       $ 17.73       $ 12.00       $ 29.73  expenses: food: take home
  ------------  ------------  ------------
       $ 52.36      $ 111.57      $ 163.93
```

A grid report with rows and columns transposed:

![grid report transposed example](docs/images/grid-report-transposed.png)

```
     expenses:     expenses:     expenses:
         food:         food:    food: take
     groceries    dining out          home         Total
       $ 34.63        $ 0.00       $ 17.73       $ 52.36  2017
       $ 57.40       $ 42.17       $ 12.00      $ 111.57  2018
  ------------  ------------  ------------  ------------
       $ 92.03       $ 42.17       $ 29.73      $ 163.93
```

An investment report:

![investment example](docs/images/investment-report.png)

```
                         $ 1,933.02   assets
                         $ 1,583.02      401k
      11.643 abcdx         $ 945.76        big co 500 idx
      22.357 lmnop         $ 448.26        bonds idx
                           $ 189.00        cash
        15.0 qwrty         $ 150.00      ira: glass idx
         5.0 yyzxx         $ 200.00      mutual: total idx
```

I don't use many of ledger's features and options, so your mileage may
vary for your own data. Please back up before trying, or make sure your
changes are committed to the source control system you certainly should
be using.

One of my goals with ledgerbil is that it shouldn't modify or reformat
your journal entries except in limited and expected ways which are
called out below.

Ledgerbil will assume a properly formatted ledger file, although it
won't necessarily enforce rules or report problems with an input file.
It will be best to feed it files that run cleanly through ledger-cli.

Please see [CONTRIBUTING.md](CONTRIBUTING.md) for a note to prospective
users and contributors.

## Building/Running/Testing

ledgerbil uses [uv](https://docs.astral.sh/uv/) and requires Python 3.13
or newer. Upgrading an install that uses `ledgerbil/settings.py`? See
[MIGRATING.md](MIGRATING.md).

```
uv sync                 # create .venv with dependencies and ledgerbil
uv run pytest           # run the test suite
uv run ruff check .     # lint
uv run ruff format .    # format
uv run ledgerbil --help # run ledgerbil
```

`uv run ledgerbil` works from inside the clone, and with
`uv run --project <clone> ledgerbil` from anywhere. With `.venv`
activated, `ledgerbil` and `python -m ledgerbil` work too.

The tests always use the sample data and config in `sample/`. To try
ledgerbil on the sample data, run it from the `sample` directory, or
point `LEDGERBIL_CONFIG` at `sample/ledgerbil.toml` (see
[ledgerbil.toml](#ledgerbiltoml) below).

Some commands (grid, inv, pass, ...) also need
[ledger](https://ledger-cli.org/) installed.

To check lint and formatting before each commit (once per clone):

```
git config core.hooksPath .githooks
```

## Ledgerbil Features

***And now!*** Here is the current state of --help, which reflects the
current state of exciting features. Each command has its own help, e.g.
`ledgerbil reconcile -h`. The older flag-only form (`ledgerbil -f
journal.ledger -r cash`) still works, listed as "deprecated legacy
switches", but a command and those switches can't be mixed.

```
$ ledgerbil --help

usage: ledgerbil [-h] [--config PATH] [-f FILE] [-S] [-r ACCT] [-R] [-s FILE]
                 [-n]
                 COMMAND ...

{helpful text omitted}

options:
  -h, --help                 show this help message and exit
  --config PATH              ledgerbil.toml to use, ahead of $LEDGERBIL_CONFIG
                             and looking in the current directory and its
                             parents

commands:
  COMMAND
    reconcile                interactively reconcile an account; -s to check
                             reconciled status
    sort                     sort ledger file(s) by transaction date
    schedule                 add due scheduled transactions to a ledger file
    grid                     ledger reports in year/month tables
    investments (inv)        nicer view of shares and dollars
    pass                     passthrough to ledger
    portfolio (port)         standalone investment tracker

deprecated legacy switches:
  -f, --file FILE            ledger file(s) to be processed
  -S, --sort                 sort the file(s) by transaction date
  -r, --reconcile ACCT       interactively reconcile ledger file(s) with this
                             account regex; scheduler/sort have no effect if
                             also specified
  -R, --reconciled-status    show accounts where reconciler previous balance
                             differs from cleared balance in ledger
  -s, --schedule FILE        scheduled transactions file, with new entries to
                             be added to -f ledger file; if given multiple
                             ledger files, will use the first; if --sort also
                             specified, sorts the ledger file after entries
                             have been added
  -n, --next-scheduled-date  show the date of the next scheduled transaction
```

## sort

Sort files by transaction date (`ledgerbil sort -f journal.ledger`, or
just `ledgerbil sort` with `journal_file` set in
[ledgerbil.toml](#ledgerbiltoml); or the deprecated
`ledgerbil -S -f journal.ledger`). Ledgerbil understands a transaction as
something that starts with a date in the first position, like so:

```
2013/05/11 abc store
    expenses: leisure: games
    liabilities: credit card                $-12.34
```

If there are comment lines or things it doesn't currently understand
(e.g. lines starting with `payee` or `account`), it will glom these
together with the nearest transaction that comes before, so that the
ordering of things will be maintained accordingly. If these items occur
before any dated transactions, they will be given a date in 1899 to
(most likely) keep them before your other transactions. (With that date
being used only for sorting purposes and not written to file.)

Sorting should only change the order of items and not otherwise modify
transactions, but note that it will "normalize" spacing so that there is
only one space between entries.

Sorting is useful with the scheduler, which will simply add entries to
the end of the specified journal file. (The schedule file itself is
always sorted after each run so that things will mostly be in order.)

## schedule

The schedule file handles recurring transactions and has two levels of
configuration.

At the top of the file, for example:

    ;; scheduler ; enter 40 days

This determines how many days ahead transactions should be entered into
the specified ledger file. Perhaps you'll run:

    ledgerbil schedule schedule.ldg --file journal.ledger

(Or the deprecated `ledgerbil --file journal.ledger --schedule
schedule.ldg`.) Add `--sort` to sort the journal afterwards. `ledgerbil
schedule schedule.ldg --next-date` (or `-n`) shows the date of the next
scheduled transaction without adding anything.

With `schedule_file` and `journal_file` set in
[ledgerbil.toml](#ledgerbiltoml), both files can be left out:
`ledgerbil schedule -S`.

This will read the ``schedule.ldg`` file and create new entries in
``journal.ledger`` up to 40 days into THE FUTURE. ``schedule.ldg`` will
also be updated to reflect next dates.

Individual entries use this format on the line below the top line:

    ;; schedule ; interval uom ; days ; interval ; notes

For example, the monthly `interval uom` (unit of measure):

```
2018/01/22 lightning electricity         ; todo
    ;; schedule ; monthly
    e: bills: electricity
    a: checking                             $75
```

Will cause entries to be created on the 22nd of every month, starting in
January 2018. The `;; schedule` line will be removed for the journal
entry. For recurring items with varying amounts, I usually include a `;
todo` comment on the top line as a reminder to go back and set the
actual amount later, but that's just a convention. You can include
whatever you want on the non-schedule lines. The only thing modified is 
the date.

Supported units are `monthly`, `weekly`, and `daily`. Weekly
transactions will recur on the same day of the week as the date in the
entry.

Other supported UOMs: `bimonthly` (every 2 months), `quarterly`,
`biannual`, `yearly`

The `days` spot can be used to specify more than one day in a month, e.g.:

```
2018/01/12 johnny paycheck
    ;; schedule ; monthly ; 15, 30
    i: wages: gross pay                   $500
    [...]
```

Will cause entries to be created on the 15th and 30th of every month. If
you start with an entry as above with 2018/01/12, it will first create
an entry on that date, and then rotate between the other two. The
schedule file entry will always show the date of the next entry to be
added.

What will this scheduled transaction do for the 30th, when confronted
with February? It will use the 28th or the 29th. You can also specify
`eom` (end of month) which will use the last day of the month, or
`eom30` which will use the 30th for every month except February, in
which it will again fall back to the 28th or the 29th.

The `days` list can also be space delimited, e.g.

    ;; schedule ; monthly ; 15 30

Finally, the `days` list is only used for `monthly` schedules. Perhaps
in the future we'll support multiple days of the week for `weekly`
schedules.

The `interval` spot can be used to specify some other interval, e.g.:

```
2018/02/17 chop chop hair
    ;; schedule ; weekly ;; every 6 weeks
    e: misc: haircuts
    l: credit card: mega                    $-18
```

You can also simply use `6` there. Ledgerbil will pick out the first
number it finds.

Daily `interval uom` will simply recur every `interval` number of days,
e.g.:

```
2018/06/15 iron bank
    ;; schedule ; daily ;; every 30 days
    e: bank: loan interest
    a: checking                             $-25
```

Would result in entries:

```
    2018-06-15 iron bank
    2018-07-15 iron bank
    2018-08-14 iron bank
    2018-09-13 iron bank
```

The last spot for `notes` isn't parsed by ledgerbil. I sometimes use it
to note when a scheduled item isn't an automated payment.

```
2018/02/17 chop chop hair
    ;; schedule ; weekly ;; every 6 weeks ; or whenevs
```

## reconcile ACCT

Interactively reconcile the account matching `ACCT` regex.
(`-s`/`--status` works across accounts instead, and takes no `ACCT`: see
[reconciled status](#reconciled-status).)

Example usage:

    ledgerbil reconcile 'bank: xyz' --file journal.ledger

(Or the deprecated `ledgerbil --file journal.ledger --reconcile 'bank:
xyz'`.) With `journal_file` set in [ledgerbil.toml](#ledgerbiltoml),
`--file` can be left out: `ledgerbil reconcile 'bank: xyz'`.

You can specify a regex for the account, e.g. `bank..xyz$` would also
work and prevent a match on your other account `bank: xyzzyx`.

Help is available at the interactive prompt:

```
> help

Documented commands (type help <topic>):
========================================
account  finish  list  quit    show       unmark
aliases  help    mark  reload  statement
```

As mentioned above, this is targeted for my own use, although it may be
suitable for those with similar needs. (I didn't spend time on some
scenarios that I would address if, miraculously, someone else cared
about them. And there are other scenarios I won't address in any
circumstance, given my aims here.)

The reconciler will error if more than one matching account is found.
Aliases aren't resolved so the same account will be seen as different if
it occurs in aliased and non-aliased form. (I keep my alias definitions
in a separate account file.) Related to this, the reconciler does *not*
handle the shortcut of marking entire transactions pending or cleared on
the top line, since we only want to work with one account at a time.

If multiple entries for the account occur in one transaction, they'll be
treated as one amount and line item while reconciling. If they have
different statuses initially, there'll be an error. (When in sync,
they'll be updated to pending/cleared status together.)

The reconciler will total up all cleared (`*`) transactions to get what
should be the "last statement balance," but only shows pending and
uncleared transactions.

The only change the reconciler will make to your data is adding or
subtracting the pending `!` and cleared `*` symbols to the white space
in front of posting lines within a transaction, but see the note below
about *how* it does this.

Reconciliation also works for commodities like `abcdx` and `lmnop` here:

```
2017/11/15 zombie investments
  * a: 401k: big co 500 idx            1.745 abcdx @   $81.23
    a: 401k: bonds idx                 2.357 lmnop @   $20.05
    a: 401k: cash             $-189
```

The quantity will be used rather than a dollar amount in this case.

Let's see the reconciler in action. For an example file:

```
2016/10/21 dolor
    i: sit amet
  * a: cash         $100

2016/10/26 lorem
    e: consectetur adipiscing elit
    a: cash         $-10

2016/10/29 ipsum
    e: sed do eiusmod
    a: cash         $-20
```

### list

(Note that there is pretty coloring in real life.)

```
$ ledgerbil reconcile cash -f xyz.ldg

   1. 2016/10/26    $-10.00   lorem
   2. 2016/10/29    $-20.00   ipsum

ending date: 2016/10/29 ending balance: (not set) cleared: $100.00

>
```

The 10/21 cash entry is counted for the cleared amount, but not shown.

Regular expressions are allowed for the `reconcile` account. Let's
say you have another account, `a: cash jar`. You can specify `-r cash$`
to limit the match. 

### statement

Will prompt you for the statement ending date and ending balance.

```
> statement
Ending Date (YYYY/MM/DD) [2016/10/29]:
Ending Balance []: 70

   1. 2016/10/26    $-10.00   lorem
   2. 2016/10/29    $-20.00   ipsum

ending date: 2016/10/29 ending balance: $70.00 cleared: $100.00
to zero: $-30.00
```

Only transactions on or before that date will be shown, with the
exception of pending transactions. All pending transactions are included
regardless of date because they're needed to make the math work.

You can mark and unmark transactions without the ending balance but you
can't finish balancing and convert pending transactions to cleared until
it's set.

Reconciler doesn't understand asset versus liability accounts so you'll
want to give a positive amount for assets and negative for liability,
assuming the normal state of these kinds of accounts.

Statement ending info is saved to `reconciler_cache_file` (from
`ledgerbil.toml`, or using the default `~/.ledgerbil_reconciler_cache`) and
restored when the reconciler is restarted.

### mark / unmark

Set transactions as pending (`!`) or remove the pending mark. You can
enter one or more line numbers, transaction amounts, or "all" for all
lines.

To specify an amount, include a decimal point, for example: `12.`
or `6.37`

If multiple transactions have the same amount, the first "available"
transaction will be used. That is: if you are marking a transaction as
pending, the reconciler will look for a match that is not already marked
pending. If all matches are already pending, it will use the first
match, which will result in a message that it has already been marked
pending.

Giving a single line number or amount by itself with no command will be
interpreted as a mark command.

```
> mark 1 2

(or)

> mark all

1. 2016/10/26    $-10.00 ! lorem
2. 2016/10/29    $-20.00 ! ipsum

ending date: 2016/10/29 ending balance: $70.00 cleared: $100.00
to zero: $0.00

> unmark 2

1. 2016/10/26    $-10.00 ! lorem
2. 2016/10/29    $-20.00   ipsum

ending date: 2016/10/29 ending balance: $70.00 cleared: $100.00
to zero: $ -20.00

> mark -20.

1. 2016/10/26    $-10.00 ! lorem
2. 2016/10/29    $-20.00 ! ipsum

ending date: 2016/10/29 ending balance: $70.00 cleared: $100.00
to zero: $ 0.00
```

The ledger file is saved after every mark/unmark command.

Ledger allows a lot of flexibility in file formatting, and in general,
ledgerbil attempts to preserve all formatting, but in this case, for
simplicity's sake, ledgerbil uses a four space indent for transaction
entries, with the `!` or `*` going in the third "space" when present.

It wouldn't be *that* hard to make it smarter about this, but I didn't
want to deal with some edge cases in the initial implementation. (And
note, again, the reconciler only works with individual account entries;
never the whole transaction on the top line.)

### show

Show transaction details

```
> show 2

2016/10/26 lorem
    e: consectetur adipiscing elit
    a: cash         $-10
```

### reload

Reload the ledger file from storage.

Ledgerbil loads the entire file into memory when it starts, and writes
after mark/unmark operations. This command lets you make an update
outside of the reconciler (e.g. in an editor) and refresh without having
to restart the program.

### finish

If "to zero" is 0, this command will update all pending (`!`) entries for
the account to cleared (`*`) and save the file.

```
> finish

last reconciled: 2016/10/29 previous balance: $ 70.00
ending date: 2016/10/29 ending balance: (not set) cleared: $70.00
```

After `finish`, the previous balance is saved in the cache (mentioned
above and more below!) and shown when you next reconcile this account,
which may be helpful for catching mistakes you make between visits to
the reconciler.

### aliases

Shows available shortcuts, for example, `m` for `mark`.

### reconciled status

`ledgerbil reconcile --status` (or `-s`, or the deprecated
`--reconciled-status`/`-R` switch) will go through all your cached
entries and compare to ledger's `--cleared` totals to see if things
have gotten out of sync somehow.

Note that where the interactive reconciler only uses
`reconciler_cache_file`, `--status` needs more stuff
configured in `ledgerbil.toml` so that ledgerbil can run ledger as an
external program.

## "ledgershell" (other commands)

The ledgershell programs use ledger to read and report on your data in
different ways. None of them modify your data.

(`portfolio` is listed with these, but isn't a ledgershell
program, and currently has nothing to do with ledger or ledger data.)

There is little documentation other than the code and `--help`, which is
included below but often changing, so please don't count on this readme 
for the latest.

### ledgerbil.toml

Settings live in a `ledgerbil.toml` file that you keep with your ledger
files, so you don't have to pass in everything every time. Copy
[`sample/ledgerbil.toml`][sample-config] next to your journal and edit
it; its comments describe each setting. Relative paths in it are
relative to the file's own directory.

```
~/ledger/
    journal.ledger
    schedule.ldg
    prices.db.ldg
    ledgerbil.toml
```

`journal_file` and `schedule_file` set the default files for the
`reconcile`, `sort` and `schedule` commands, so `-f` and
`SCHEDULE_FILE` can be left out. A `-f` given on the command line
replaces the default rather than adding to it. (The deprecated legacy
switches don't use these defaults.)

ledgerbil looks for the file in this order:

1. the path given with `--config PATH` (before or after the command)
2. the path in the `LEDGERBIL_CONFIG` environment variable
3. `ledgerbil.toml` in the current directory or any parent directory
4. `~/.config/ledgerbil/config.toml` (or under `$XDG_CONFIG_HOME`), which
   can be a symlink to your real file, so ledgerbil finds it from any
   directory:

   ```
   mkdir -p ~/.config/ledgerbil
   ln -s ~/ledger/ledgerbil.toml ~/.config/ledgerbil/config.toml
   ```

Without one, built-in defaults are enough for sorting, the scheduler and
most of the reconciler.

If you used `ledgerbil/settings.py` before, see
[MIGRATING.md](MIGRATING.md).

[sample-config]: /sample/ledgerbil.toml

### grid

```
usage: ledgerbil grid [-h] [--config PATH] [-y | -m] [-b DATE] [-e DATE]
                      [-p PERIOD] [--current] [--depth N] [--payees]
                      [--net-worth] [--limit-rows N] [-T] [-s SORT] [-t]
                      [--csv] [--tab] [--no-color]

Show ledger balance report in tabular form with years or months as the
columns. Begin, end, and period params are handled as ledger interprets
them, and all arguments not defined here are passed through to ledger.

Don't specify bal, balance, reg, or register!

e.g. ledgerbil grid expenses -p 'last 2 years' will show expenses for
last two years with separate columns for the years.

Begin and end dates only determine the range for which periods will be
reported. They do not limit included entries within a period. For
example, with --year periods, specifying --end 2018/07/01 will cause
all of 2018 to be included.

Currently supports ledger --flat reports. (Although you don't specify
--flat.)

Payee reports will also pass through ledger arguments. It is best to
specify an account to constrain the query, e.g. expenses. If not given
any accounts, ledger gives odd results for the query used by ledgerbil:

register --group-by '(payee)' --collapse --subtotal --depth 1

options:
  -h, --help           show this help message and exit
  --config PATH        ledgerbil.toml to use, ahead of $LEDGERBIL_CONFIG and
                       looking in the current directory and its parents
  -y, --year           year grid (default)
  -m, --month          month grid
  -b, --begin DATE     begin date
  -e, --end DATE       end date
  -p, --period PERIOD  period expression
  --current            exclude future transactions
  --depth N            limit the depth of account tree for account reports
  --payees             show results by payee (results may be nonsensical if
                       you do not specify accounts, e.g. expenses)
  --net-worth          show net worth at end of periods
  --limit-rows N       limit the number of rows shown to top N
  -T, --total-only     show only the total column
  -s, --sort SORT      sort by specified column header, or "row" to sort by
                       account or payee (default: by total)
  -t, --transpose      transpose columns and rows
  --csv                output as csv
  --tab                output as tsv (tab-delimited)
  --no-color           output without color
```

### investments (or inv)

```
usage: ledgerbil investments [-h] [--config PATH] [-a ACCOUNTS] [-e DATE] [-c]

Viewing shares with --exchange is kind of weird in ledger. This creates
a report that shows share totals and dollar amounts in a nicer way.

options:
  -h, --help               show this help message and exit
  --config PATH            ledgerbil.toml to use, ahead of $LEDGERBIL_CONFIG
                           and looking in the current directory and its
                           parents
  -a, --accounts ACCOUNTS  balances for specified accounts (default: 401k or
                           ira or mutual)
  -e, --end DATE           end date (default: tomorrow)
  -c, --command            print ledger commands used
```

### pass (passthrough to ledger)

This is useful for running ledger against the sample files included
in this repo, e.g. from the `sample` directory.

```
usage: ledgerbil pass [-h] [--config PATH] [--command]

Pass through args to ledger, running ledger with config from
ledgerbil.toml

options:
  -h, --help     show this help message and exit
  --config PATH  ledgerbil.toml to use, ahead of $LEDGERBIL_CONFIG and
                 looking in the current directory and its parents
  --command      print ledger command used
```

### portfolio (or port)

If anything needs documentation, it's this oddball program. But then
again, this is a particularly apt example of something tailored to my
own interests.

I once read some advice for simple investment tracking which I
translated into an Excel spreadsheet, and then wrote a crazy mess of VBA
code to work with it, and then tamed that code slightly when translating
into an OpenOffice.org spreadsheet with its VBA-like macro language,
and now have finally brought into ledgerbil with this thing. (You can
decide for yourself how crazy is the current mess of code.)

You can run it with the included [sample data](/sample), and one of the
things it will produce is a report like this:

![portfolio report example](docs/images/portfolio-report.png)

```
6 years, 4 accounts: 401k: big co 500 idx, 401k: bonds idx, ...

year    contrib   transfers        value   gain %     gain val    all %    3yr %    5yr %
2015    $ 1,000    $ 29,000     $ 33,093    20.62      $ 3,093    20.62
2016    $ 8,235    $ 10,000     $ 59,407    19.14      $ 8,079    19.88
2017      $ 750                 $ 81,322    35.40     $ 21,165    24.84    24.84
2018                            $ 81,322     0.00          $ 0    18.11    17.28
2019      $ 600    $ -5,000     $ 84,061     9.02      $ 7,139    16.23    13.86    16.23
2020      $ 450                 $ 80,493    -4.77     $ -4,018    12.44     1.26    10.87
       $ 11,035    $ 34,000                           $ 35,458
```

It is currently a breathtakingly manual process to add data to the
`portfolio.json` file and I imagine few people will want to bother with
it, even if it made any sense.

```
usage: ledgerbil portfolio [-h] [--config PATH] [-a REGEX] [-L LABELS] [-c]
                           [-C] [-s SORT] [-H] [-l]

Portfolio! This is currently independent of ledger data although
eventually some integration would be swell. Uses a json data file
to give you a simple yearly view of your investing portfolio.

options:
  -h, --help              show this help message and exit
  --config PATH           ledgerbil.toml to use, ahead of $LEDGERBIL_CONFIG and looking in the current directory and its parents
  -a, --accounts REGEX    include accounts that match this regex, default = .* (all)
  -L, --labels LABELS     include accounts that match these labels
  -c, --compare           compare accounts or labels (if --labels, will group by labels)
  -C, --compare-accounts  compare accounts only (labels still modifies included accounts)
  -s, --sort SORT         sort comparison report by:
                          	v (alue)
                          	g (ain value)
                          	y (ears)
                          	a (ll years gain) default
                          	1 (year gain)
                          	3 (year gain)
                          	5 (year gain)
                          	10 (year gain)
  -H, --history           show account history
  -l, --list              list account names and labels
```

## License

Copyright (C) 2013-2026 Scott Carpenter

ledgerbil is free software: you can redistribute it and/or modify it
under the terms of the GNU General Public License as published by the
Free Software Foundation, either version 3 of the License, or (at your
option) any later version. See [LICENSE](LICENSE) for the full text.

ledgerbil is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
FITNESS FOR A PARTICULAR PURPOSE.

This applies to every file in this repository unless the file says
otherwise.
