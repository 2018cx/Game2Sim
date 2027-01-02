"""The native reference and measured losing/shortcut plans are called through env.trial."""
def win(task):
    return task('win')
def lose(task):
    return task('lose')
def shortcut(task):
    return task('shortcut')
def nothing(task):
    return task('nothing')
