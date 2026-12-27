// The users: seven in ten read Arabic, half of them want alerts about the whole world too, and each has a text size and a speed of their own.
export const who = i => ({ i, lang: i % 10 < 7 ? 'ar' : 'en', mode: i % 2 ? 'world' : 'all', size: i % 3, rate: [1, 1.2, 1.4, .8][i % 4] });
