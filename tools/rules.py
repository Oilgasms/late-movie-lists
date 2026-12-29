"""What gets on Channel 5 and what doesn't, as patterns for video titles, channels and artists."""
import re

# titles that are not proper music videos
BAD = re.compile('lyric|letra|visuali[sz]er|\\baudio\\b|trailer|teaser|behind|interview|making of|karaoke|reaction|playlist|#shorts|snippet|preview|commentary|cover\\b|slowed|sped up|1 hour|loop|full (album|set|concert|performance|show)|album stream|instrumental|remix|tutorial|review|explained|live at the (grammy|bet|brit)|dance (practice|video)|vertical|christmas|coreograf|choreo|和訳|clean version|animated cover|acapella|mashup|documentary|podcast|unboxing|episode|festival set|vlog|bts\\b.*scenes', re.I)
# live versions and sessions
LIVE = re.compile('\\blive (at|from|in|on|session|performance|video|version|lounge|@)|[\\(\\[]live|[-–|] live\\b|official live|live[\\)\\]]|session|tiny desk|performance|unplugged|acoustic|from the basement|take away show|colou?rs show|a colors|colbert|tonight show|kimmel|\\bsnl\\b|kexp|in studio|rehearsal|stripped|one take|\\btour\\b|concert', re.I)
# titles that say they are the official video
MARK = re.compile('official.{0,14}video|music video|video oficial|videoclip|clip officiel|official clip|\\((video|official|mv|m/v)\\)|\\bm/?v\\b|official 4k|\\[video\\]|directed by|short film|vídeo', re.I)
# old videos posted again
REUP = re.compile('remaster|\\bhd\\b|upgrade|\\b(19[5-9]\\d|200\\d|201[0-6])\\b|anniversary|parody|version\\b|reprise|cover|teaser|part \\d of|b-?roll|recap|making|mix\\b|compilation|medley|megamix|ver\\.|karaoke|full album|playlist', re.I)
# record labels' channels
LAB = re.compile('VEVO|Records|Recordings|Sub Pop|4AD|XL|Matador|Domino|Jagjaguwar|Epitaph|ANTI|Atlantic|Republic|Interscope|Columbia|Warner|Island|Capitol|Big Machine|BigLoud|Big Loud|Def Jam|Nonesuch|Stones Throw|Top Dawg|Secretly|Dead Oceans|Partisan|Fat Possum|COLORS|KEXP|NPR Music|BROKEN BOW|Nashville|HYBE|SMTOWN|JYP|Bighit|Sony|Universal', re.I)
# metal labels
MLAB = re.compile('relapse|metal|century media|nuclear blast|20 ?buck spin|profound lore|season of mist|southern lord|napalm|closed casket|prosthetic|earache|deathwish|gilead|flenser|roadrunner|maggot|triple b|convulse|daze$|streets of hate', re.I)
# metal acts
METAL = re.compile('blood incantation|deafheaven|knocked loose|chat pile|touch[ée] amor|underoath|novelists|boris|primitive man|dying fetus|elder$|autopsy|wormrot|thantifaxath|civerous|artificial brain|ad nauseam|high on fire|neurosis|honningbarna|portal$|jeromes dream|agriculture|hirs|sumac|zeal|gulch|metal|bad brains|spiritbox|ghost$|slipknot|metallica|bring me|poppy|kix|wednesday 13|sleep token|petrol girls|oxbow|sprain$|daughters$|death grips|primus|godflesh|swans|polyphia|sematary', re.I)
# more metal acts
MET2 = re.compile('\bwolves in the throne room\b|^no cure$|^(deafheaven|portrayal of guilt|gulch|full of hell|power trip|code orange|harm.?s way|jesus piece|vein|trash talk|cloud rat|thou|emma ruth|converge|cave in|inter arma|khemmis|yob|sumac|baroness|mastodon|gojira|architects|parkway|northlane|make them suffer|polaris|spiritbox|sleep token|venom prison|gel|zulu|end it|drain|mindforce|fury|incendiary|krallice|horrendous|tomb mold|pallbearer|windhand|uniform|the body|the armed|nails|gatecreeper|creeping death|frozen soul|sanguisugabogg|kublai khan|terror|hatebreed|judiciary|speed|militarie|fiddlehead|sunn|lamb of god|megadeth|iron maiden|ozzy|judas|marilyn manson|rammstein|avenged|deftones|tool|system of a down|korn|bodysnatcher|lorna shore|in hearts wake|ocean grove|the amity|thy art|babymetal)', re.I)
