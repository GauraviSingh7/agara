# Checking the guest page's words

These are drafts written by an AI. No native speaker has checked them, so people still read English.
This file is made by `cd frontend && npm run translation-sheet`. Mark a copy, as it is overwritten.

1. Find two people who read English and the language well. Each goes through its table alone.
2. In the last column write OK, or better words. Keep `{name}`, `{language}`, `{minutes}` and `{place}`.
3. Use the respectful "you", as to a grandparent, and words that are said at home.
4. Read the **(consent)** lines twice: she agrees to a recording on the strength of them.
5. When both agree, put the changes in `frontend/src/voice/words/guest/<code>.ts`, change
   `isChecked: false` to `true`, and make this sheet again.

## Bengali (`bn.ts`)

Not checked yet, so people read English.

| Line | English | Draft | OK or better words |
|---|---|---|---|
| `languageNames.en-IN` | English | ইংরেজি | |
| `languageNames.hi-IN` | Hindi | হিন্দি | |
| `languageNames.bn-IN` | Bengali | বাংলা | |
| `languageNames.gu-IN` | Gujarati | গুজরাটি | |
| `languageNames.kn-IN` | Kannada | কন্নড় | |
| `languageNames.ml-IN` | Malayalam | মালয়ালম | |
| `languageNames.mr-IN` | Marathi | মারাঠি | |
| `languageNames.od-IN` | Odia | ওড়িয়া | |
| `languageNames.pa-IN` | Punjabi | পাঞ্জাবি | |
| `languageNames.ta-IN` | Tamil | তামিল | |
| `languageNames.te-IN` | Telugu | তেলুগু | |
| `letter.from` | From | প্রেরক | |
| `letter.to` | To | প্রাপক | |
| `player.play` | Play | শুনুন | |
| `player.pause` | Pause | থামান | |
| `player.failed` | It didn't play. Tap to try again. | আওয়াজ চলল না। আবার ছুঁয়ে দেখুন। | |
| `thought.listenTo` | Listen to {name} | {name}-এর গলা শুনুন | |
| `thought.photoFrom` | A photo from {name} | {name}-এর পাঠানো ছবি | |
| `thought.inLanguage` | In {language} | {language} ভাষায় | |
| `thought.findingWords` | Writing down the words… | কথাগুলো লেখা হচ্ছে… | |
| `thought.readAloud` | Read it to me | পড়ে শোনান | |
| `thought.computerVoice` | A computer voice reads this, not {name}. | এটা কম্পিউটারের গলা, {name}-এর নয়। | |
| `thought.exactWords` | {name}'s exact words | {name}-এর নিজের কথা | |
| `recorder.start` | Start recording | বলা শুরু করুন | |
| `recorder.stop` | Stop recording | বলা শেষ করুন | |
| `recorder.asking` | Allow the microphone to begin | শুরু করতে মাইক ব্যবহারের অনুমতি দিন | |
| `recorder.blocked` | The microphone is off for this page. Turn it on in your browser settings, or write instead. | এই পাতার জন্য মাইক বন্ধ আছে। ব্রাউজারের সেটিংসে চালু করুন, অথবা লিখে পাঠান। | |
| `recorder.unsupported` | This browser can't record. You can write instead. | এই ব্রাউজারে গলা রেকর্ড করা যায় না। লিখে পাঠাতে পারেন। | |
| `recorder.listening` | Listening… | শুনছি… | |
| `recorder.again` | Record again | আবার বলুন | |
| `recorder.yours` | Your recording | আপনার রেকর্ডিং | |
| `times.question` | When can you talk to {name} for {minutes} minutes? | {name}-এর সঙ্গে {minutes} মিনিট কখন কথা বলতে পারবেন? | |
| `times.none` | None of these | এর কোনোটাই নয় | |
| `times.tapOne` | Tap a time that suits you. | আপনার সুবিধার সময়টিতে চাপুন। | |
| `times.listen` | Listen | শুনুন | |
| `times.stopListening` | Stop | থামান | |
| `times.agreed` | You will talk to {name} | {name}-এর সঙ্গে কথা বলার সময় ঠিক হল | |
| `times.join` | Join the call | কলে যোগ দিন | |
| `times.keepPhoneNear` | Keep your phone near you then. | তখন ফোনটা কাছে রাখবেন। | |
| `times.noneTitle` | None of these times suit you | এই সময়গুলোর কোনোটাই আপনার সুবিধার নয় | |
| `times.over` | These times have passed | এই সময়গুলো পেরিয়ে গেছে | |
| `times.sayWhen` | Tell {name} below when you are free. | আপনি কখন ফাঁকা থাকবেন, নিচে {name}-কে জানান। | |
| `times.wantsToMeet` | {name} wants to meet you | {name} আপনার সঙ্গে দেখা করতে চায় | |
| `times.willMeet` | You will meet {name} | {name}-এর সঙ্গে দেখা করা ঠিক হল | |
| `times.at` | At {place} | জায়গা: {place} | |
| `times.yourHome` | At your home | জায়গা: আপনার বাড়ি | |
| `times.theirHome` | At {name}'s home | জায়গা: {name}-এর বাড়ি | |
| `times.noPlace` | Place not decided yet | জায়গা এখনও ঠিক হয়নি | |
| `times.map` | Open in Maps | ম্যাপে দেখুন | |
| `guest.loading` | Opening your letter… | আপনার চিঠি খুলছে… | |
| `guest.offlineTitle` | No connection | ইন্টারনেট নেই | |
| `guest.offlineBody` | Check your internet and try again. | ইন্টারনেট দেখে নিয়ে আবার চেষ্টা করুন। | |
| `guest.tryAgain` | Try again | আবার চেষ্টা করুন | |
| `guest.closedTitle` | This letter can't be opened | এই চিঠি খোলা যাচ্ছে না | |
| `guest.closedBody` | The link has expired or was cancelled. Ask for a new one. | লিঙ্কের মেয়াদ শেষ হয়েছে বা বাতিল করা হয়েছে। নতুন লিঙ্ক চেয়ে নিন। | |
| `guest.call` | Call {name} | {name}-কে ফোন করুন | |
| `guest.callNote` | Your phone will open. Press its call button. | আপনার ফোন খুলবে। সেখানে কল বোতামটি টিপুন। | |
| `guest.replyTitle` | Answer {name} | {name}-কে উত্তর দিন | |
| `guest.replyByVoice` | Reply by voice | মুখে বলে উত্তর দিন | |
| `guest.writeBack` | Write back | লিখে উত্তর দিন | |
| `guest.writeLabel` | Your answer | আপনার উত্তর | |
| `guest.send` | Send | পাঠান | |
| `guest.sending` | Sending… | পাঠানো হচ্ছে… | |
| `guest.cancel` | Go back | ফিরে যান | |
| `guest.sentTitle` | Sent to {name} | {name}-কে পাঠানো হল | |
| `guest.sentBody` | You can close this page now. | এবার এই পাতা বন্ধ করতে পারেন। | |
| `guest.keptTitle` | Saved on this phone | এই ফোনে রাখা আছে | |
| `guest.keptBody` | There's no internet right now. Keep this page open, and it will be sent when you're back online. | এখন ইন্টারনেট নেই। এই পাতা খোলা রাখুন। ইন্টারনেট এলেই পাঠানো হবে। | |
| `guest.replyAgain` | Send another reply | আরেকটা উত্তর পাঠান | |
| `guest.failed` | That didn't send. Please try again. | পাঠানো গেল না। আবার চেষ্টা করুন। | |
| `guest.askTitle` **(consent)** | Before you answer | উত্তর দেওয়ার আগে | |
| `guest.askWho` **(consent)** | Only {name} gets your answer. | আপনার উত্তর শুধু {name}-ই পাবে। | |
| `guest.askSarvam` **(consent)** | Sarvam AI, a company in India, writes down your words and translates them for {name}. | Sarvam AI নামে ভারতের একটি কোম্পানি আপনার কথা লিখে নেয় এবং {name}-এর জন্য অনুবাদ করে। | |
| `guest.askDelete` **(consent)** | Your answer is kept until you delete it. You can do that here at any time. | আপনি মুছে না দেওয়া পর্যন্ত আপনার উত্তর রাখা থাকবে। যেকোনো সময় এখান থেকেই মুছতে পারবেন। | |
| `guest.agree` **(consent)** | Yes, that's fine | হ্যাঁ, ঠিক আছে | |
| `guest.disagree` **(consent)** | No, go back | না, ফিরে যান | |
| `guest.deleteAnswer` | Delete my answer | আমার উত্তর মুছে দিন | |
| `guest.deleteSure` | Delete everything you sent here? | এখানে আপনার পাঠানো সবকিছু মুছে দেবেন? | |
| `guest.deleteBody` | Nobody will be able to hear or read it any more, and it can't be brought back. | আর কেউ এটা শুনতে বা পড়তে পারবে না, আর ফিরিয়ে আনাও যাবে না। | |
| `guest.deleteYes` | Yes, delete it | হ্যাঁ, মুছে দিন | |
| `guest.deleteNo` | No, keep it | না, থাক | |
| `guest.deletedTitle` | Your answer is deleted | আপনার উত্তর মুছে দেওয়া হয়েছে | |
| `guest.deletedBody` | Your recordings and words are gone. | আপনার রেকর্ডিং আর কথাগুলো আর নেই। | |
| `guest.deleteFailed` | It isn't deleted yet. Check your internet and try again. | এখনও মোছা হয়নি। ইন্টারনেট দেখে নিয়ে আবার চেষ্টা করুন। | |
| `guest.neverAsks` | This page never asks for money, a code or a password. | এই পাতা কখনও টাকা, কোনও কোড বা পাসওয়ার্ড চায় না। | |
| `guest.closedDelete` | If you answered this letter, you can still delete your answer. | এই চিঠির উত্তর দিয়ে থাকলে, আপনার উত্তর এখনও মুছতে পারেন। | |

Dates and times come from the phone, and may differ a little between phones. In India time:

| English | On the page | OK? |
|---|---|---|
| Sunday, 27 December, 8:30 am | রবিবার ২৭ ডিসেম্বর, সকাল ৮:৩০ | |
| Monday, 28 December, 12:30 pm | সোমবার ২৮ ডিসেম্বর, দুপুর ১২:৩০ | |
| Friday, 1 January, 7:00 pm | শুক্রবার ১ জানুয়ারী, সন্ধ্যা ৭:০০ | |

## Gujarati (`gu.ts`)

Not checked yet, so people read English.

| Line | English | Draft | OK or better words |
|---|---|---|---|
| `languageNames.en-IN` | English | અંગ્રેજી | |
| `languageNames.hi-IN` | Hindi | હિન્દી | |
| `languageNames.bn-IN` | Bengali | બંગાળી | |
| `languageNames.gu-IN` | Gujarati | ગુજરાતી | |
| `languageNames.kn-IN` | Kannada | કન્નડ | |
| `languageNames.ml-IN` | Malayalam | મલયાલમ | |
| `languageNames.mr-IN` | Marathi | મરાઠી | |
| `languageNames.od-IN` | Odia | ઓડિયા | |
| `languageNames.pa-IN` | Punjabi | પંજાબી | |
| `languageNames.ta-IN` | Tamil | તમિલ | |
| `languageNames.te-IN` | Telugu | તેલુગુ | |
| `letter.from` | From | મોકલનાર | |
| `letter.to` | To | પ્રતિ | |
| `player.play` | Play | સાંભળો | |
| `player.pause` | Pause | રોકો | |
| `player.failed` | It didn't play. Tap to try again. | અવાજ ન વાગ્યો. ફરી અડકો. | |
| `thought.listenTo` | Listen to {name} | {name} નો અવાજ સાંભળો | |
| `thought.photoFrom` | A photo from {name} | {name} એ મોકલેલો ફોટો | |
| `thought.inLanguage` | In {language} | {language} ભાષામાં | |
| `thought.findingWords` | Writing down the words… | શબ્દો લખાઈ રહ્યા છે… | |
| `thought.readAloud` | Read it to me | વાંચી સંભળાવો | |
| `thought.computerVoice` | A computer voice reads this, not {name}. | આ કમ્પ્યુટરનો અવાજ છે, {name} નો નહીં. | |
| `thought.exactWords` | {name}'s exact words | {name} ના પોતાના શબ્દો | |
| `recorder.start` | Start recording | બોલવાનું શરૂ કરો | |
| `recorder.stop` | Stop recording | બોલવાનું પૂરું કરો | |
| `recorder.asking` | Allow the microphone to begin | શરૂ કરવા માઇક વાપરવાની પરવાનગી આપો | |
| `recorder.blocked` | The microphone is off for this page. Turn it on in your browser settings, or write instead. | આ પાના માટે માઇક બંધ છે. બ્રાઉઝરના સેટિંગ્સમાં ચાલુ કરો, અથવા લખીને મોકલો. | |
| `recorder.unsupported` | This browser can't record. You can write instead. | આ બ્રાઉઝરમાં અવાજ રેકોર્ડ થઈ શકતો નથી. તમે લખીને મોકલી શકો છો. | |
| `recorder.listening` | Listening… | સાંભળીએ છીએ… | |
| `recorder.again` | Record again | ફરી બોલો | |
| `recorder.yours` | Your recording | તમારું રેકોર્ડિંગ | |
| `times.question` | When can you talk to {name} for {minutes} minutes? | {name} સાથે {minutes} મિનિટ ક્યારે વાત કરી શકશો? | |
| `times.none` | None of these | આમાંથી એકેય નહીં | |
| `times.tapOne` | Tap a time that suits you. | તમને અનુકૂળ સમય પર ટૅપ કરો. | |
| `times.listen` | Listen | સાંભળો | |
| `times.stopListening` | Stop | બંધ કરો | |
| `times.agreed` | You will talk to {name} | {name} સાથે વાત કરવાનો સમય નક્કી થયો | |
| `times.join` | Join the call | કૉલમાં જોડાઓ | |
| `times.keepPhoneNear` | Keep your phone near you then. | તે સમયે ફોન પાસે રાખજો. | |
| `times.noneTitle` | None of these times suit you | આમાંનો કોઈ સમય તમને અનુકૂળ નથી | |
| `times.over` | These times have passed | આ સમય વીતી ગયા છે | |
| `times.sayWhen` | Tell {name} below when you are free. | તમને ક્યારે ફાવશે તે નીચે {name} ને જણાવો. | |
| `times.wantsToMeet` | {name} wants to meet you | {name} તમને મળવા માંગે છે | |
| `times.willMeet` | You will meet {name} | {name} ને મળવાનું નક્કી થયું | |
| `times.at` | At {place} | જગ્યા: {place} | |
| `times.yourHome` | At your home | જગ્યા: તમારું ઘર | |
| `times.theirHome` | At {name}'s home | જગ્યા: {name} નું ઘર | |
| `times.noPlace` | Place not decided yet | જગ્યા હજી નક્કી નથી | |
| `times.map` | Open in Maps | નકશામાં જુઓ | |
| `guest.loading` | Opening your letter… | તમારો પત્ર ખૂલી રહ્યો છે… | |
| `guest.offlineTitle` | No connection | ઇન્ટરનેટ નથી | |
| `guest.offlineBody` | Check your internet and try again. | ઇન્ટરનેટ તપાસો અને ફરી પ્રયત્ન કરો. | |
| `guest.tryAgain` | Try again | ફરી પ્રયત્ન કરો | |
| `guest.closedTitle` | This letter can't be opened | આ પત્ર ખોલી શકાતો નથી | |
| `guest.closedBody` | The link has expired or was cancelled. Ask for a new one. | લિંકની મુદત પૂરી થઈ છે અથવા તે રદ થઈ છે. નવી લિંક માંગો. | |
| `guest.call` | Call {name} | {name} ને ફોન કરો | |
| `guest.callNote` | Your phone will open. Press its call button. | તમારો ફોન ખૂલશે. તેમાં કૉલનું બટન દબાવો. | |
| `guest.replyTitle` | Answer {name} | {name} ને જવાબ આપો | |
| `guest.replyByVoice` | Reply by voice | બોલીને જવાબ આપો | |
| `guest.writeBack` | Write back | લખીને જવાબ આપો | |
| `guest.writeLabel` | Your answer | તમારો જવાબ | |
| `guest.send` | Send | મોકલો | |
| `guest.sending` | Sending… | મોકલાય છે… | |
| `guest.cancel` | Go back | પાછા જાઓ | |
| `guest.sentTitle` | Sent to {name} | {name} ને મોકલી દીધું | |
| `guest.sentBody` | You can close this page now. | હવે તમે આ પાનું બંધ કરી શકો છો. | |
| `guest.keptTitle` | Saved on this phone | આ ફોનમાં સાચવ્યું છે | |
| `guest.keptBody` | There's no internet right now. Keep this page open, and it will be sent when you're back online. | અત્યારે ઇન્ટરનેટ નથી. આ પાનું ખુલ્લું રાખો. ઇન્ટરનેટ આવશે ત્યારે મોકલાશે. | |
| `guest.replyAgain` | Send another reply | બીજો જવાબ મોકલો | |
| `guest.failed` | That didn't send. Please try again. | મોકલી શકાયું નહીં. ફરી પ્રયત્ન કરો. | |
| `guest.askTitle` **(consent)** | Before you answer | જવાબ આપતાં પહેલાં | |
| `guest.askWho` **(consent)** | Only {name} gets your answer. | તમારો જવાબ ફક્ત {name} ને જ મળશે. | |
| `guest.askSarvam` **(consent)** | Sarvam AI, a company in India, writes down your words and translates them for {name}. | Sarvam AI નામની ભારતની કંપની તમારા શબ્દો લખે છે અને {name} માટે તેનો અનુવાદ કરે છે. | |
| `guest.askDelete` **(consent)** | Your answer is kept until you delete it. You can do that here at any time. | તમે કાઢી ન નાખો ત્યાં સુધી તમારો જવાબ સાચવી રાખવામાં આવશે. તમે ગમે ત્યારે અહીંથી કાઢી શકો છો. | |
| `guest.agree` **(consent)** | Yes, that's fine | હા, બરાબર છે | |
| `guest.disagree` **(consent)** | No, go back | ના, પાછા જાઓ | |
| `guest.deleteAnswer` | Delete my answer | મારો જવાબ કાઢી નાખો | |
| `guest.deleteSure` | Delete everything you sent here? | તમે અહીં મોકલેલું બધું કાઢી નાખવું છે? | |
| `guest.deleteBody` | Nobody will be able to hear or read it any more, and it can't be brought back. | પછી કોઈ તેને સાંભળી કે વાંચી શકશે નહીં, અને તે પાછું લાવી શકાશે નહીં. | |
| `guest.deleteYes` | Yes, delete it | હા, કાઢી નાખો | |
| `guest.deleteNo` | No, keep it | ના, રહેવા દો | |
| `guest.deletedTitle` | Your answer is deleted | તમારો જવાબ કાઢી નાખ્યો છે | |
| `guest.deletedBody` | Your recordings and words are gone. | તમારાં રેકોર્ડિંગ અને શબ્દો હવે રહ્યાં નથી. | |
| `guest.deleteFailed` | It isn't deleted yet. Check your internet and try again. | હજી કાઢી શકાયું નથી. ઇન્ટરનેટ તપાસો અને ફરી પ્રયત્ન કરો. | |
| `guest.neverAsks` | This page never asks for money, a code or a password. | આ પાનું ક્યારેય પૈસા, કોઈ કોડ કે પાસવર્ડ માંગતું નથી. | |
| `guest.closedDelete` | If you answered this letter, you can still delete your answer. | જો તમે આ પત્રનો જવાબ આપ્યો હોય, તો તમે તે હજી પણ કાઢી શકો છો. | |

Dates and times come from the phone, and may differ a little between phones. In India time:

| English | On the page | OK? |
|---|---|---|
| Sunday, 27 December, 8:30 am | રવિવાર, 27 ડિસેમ્બર, સવારે 8:30 | |
| Monday, 28 December, 12:30 pm | સોમવાર, 28 ડિસેમ્બર, બપોરે 12:30 | |
| Friday, 1 January, 7:00 pm | શુક્રવાર, 1 જાન્યુઆરી, સાંજે 7:00 | |

## Kannada (`kn.ts`)

Not checked yet, so people read English.

| Line | English | Draft | OK or better words |
|---|---|---|---|
| `languageNames.en-IN` | English | ಇಂಗ್ಲಿಷ್ | |
| `languageNames.hi-IN` | Hindi | ಹಿಂದಿ | |
| `languageNames.bn-IN` | Bengali | ಬಂಗಾಳಿ | |
| `languageNames.gu-IN` | Gujarati | ಗುಜರಾತಿ | |
| `languageNames.kn-IN` | Kannada | ಕನ್ನಡ | |
| `languageNames.ml-IN` | Malayalam | ಮಲಯಾಳಂ | |
| `languageNames.mr-IN` | Marathi | ಮರಾಠಿ | |
| `languageNames.od-IN` | Odia | ಒಡಿಯಾ | |
| `languageNames.pa-IN` | Punjabi | ಪಂಜಾಬಿ | |
| `languageNames.ta-IN` | Tamil | ತಮಿಳು | |
| `languageNames.te-IN` | Telugu | ತೆಲುಗು | |
| `letter.from` | From | ಕಳುಹಿಸಿದವರು | |
| `letter.to` | To | ಪಡೆಯುವವರು | |
| `player.play` | Play | ಕೇಳಿ | |
| `player.pause` | Pause | ನಿಲ್ಲಿಸಿ | |
| `player.failed` | It didn't play. Tap to try again. | ಧ್ವನಿ ಬರಲಿಲ್ಲ. ಮತ್ತೆ ಒತ್ತಿ. | |
| `thought.listenTo` | Listen to {name} | {name} ಅವರ ಧ್ವನಿ ಕೇಳಿ | |
| `thought.photoFrom` | A photo from {name} | {name} ಕಳುಹಿಸಿದ ಫೋಟೋ | |
| `thought.inLanguage` | In {language} | {language} ಭಾಷೆಯಲ್ಲಿ | |
| `thought.findingWords` | Writing down the words… | ಮಾತುಗಳನ್ನು ಬರೆಯಲಾಗುತ್ತಿದೆ… | |
| `thought.readAloud` | Read it to me | ಓದಿ ಹೇಳಿ | |
| `thought.computerVoice` | A computer voice reads this, not {name}. | ಇದು ಕಂಪ್ಯೂಟರ್ ಧ್ವನಿ, {name} ಅವರದ್ದಲ್ಲ. | |
| `thought.exactWords` | {name}'s exact words | {name} ಅವರದ್ದೇ ಮಾತುಗಳು | |
| `recorder.start` | Start recording | ಮಾತನಾಡಲು ಶುರುಮಾಡಿ | |
| `recorder.stop` | Stop recording | ಮಾತು ಮುಗಿಸಿ | |
| `recorder.asking` | Allow the microphone to begin | ಶುರುಮಾಡಲು ಮೈಕ್ ಬಳಸಲು ಅನುಮತಿ ಕೊಡಿ | |
| `recorder.blocked` | The microphone is off for this page. Turn it on in your browser settings, or write instead. | ಈ ಪುಟಕ್ಕೆ ಮೈಕ್ ಬಂದ್ ಆಗಿದೆ. ಬ್ರೌಸರ್ ಸೆಟ್ಟಿಂಗ್ಸ್‌ನಲ್ಲಿ ಆನ್ ಮಾಡಿ, ಅಥವಾ ಬರೆದು ಕಳುಹಿಸಿ. | |
| `recorder.unsupported` | This browser can't record. You can write instead. | ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಧ್ವನಿ ರೆಕಾರ್ಡ್ ಮಾಡಲು ಆಗುವುದಿಲ್ಲ. ಬರೆದು ಕಳುಹಿಸಬಹುದು. | |
| `recorder.listening` | Listening… | ಕೇಳುತ್ತಿದ್ದೇವೆ… | |
| `recorder.again` | Record again | ಮತ್ತೆ ಮಾತನಾಡಿ | |
| `recorder.yours` | Your recording | ನಿಮ್ಮ ರೆಕಾರ್ಡಿಂಗ್ | |
| `times.question` | When can you talk to {name} for {minutes} minutes? | {name} ಅವರ ಜೊತೆ {minutes} ನಿಮಿಷ ಯಾವಾಗ ಮಾತನಾಡಬಹುದು? | |
| `times.none` | None of these | ಇವುಗಳಲ್ಲಿ ಯಾವುದೂ ಬೇಡ | |
| `times.tapOne` | Tap a time that suits you. | ನಿಮಗೆ ಅನುಕೂಲವಾದ ಸಮಯವನ್ನು ಒತ್ತಿ. | |
| `times.listen` | Listen | ಕೇಳಿ | |
| `times.stopListening` | Stop | ನಿಲ್ಲಿಸಿ | |
| `times.agreed` | You will talk to {name} | {name} ಅವರ ಜೊತೆ ಮಾತನಾಡುವ ಸಮಯ ನಿಗದಿಯಾಯಿತು | |
| `times.join` | Join the call | ಕರೆಗೆ ಸೇರಿ | |
| `times.keepPhoneNear` | Keep your phone near you then. | ಆ ಸಮಯದಲ್ಲಿ ಫೋನ್ ಹತ್ತಿರ ಇಟ್ಟುಕೊಳ್ಳಿ. | |
| `times.noneTitle` | None of these times suit you | ಈ ಯಾವ ಸಮಯವೂ ನಿಮಗೆ ಹೊಂದುವುದಿಲ್ಲ | |
| `times.over` | These times have passed | ಈ ಸಮಯಗಳು ಕಳೆದುಹೋಗಿವೆ | |
| `times.sayWhen` | Tell {name} below when you are free. | ನಿಮಗೆ ಯಾವಾಗ ಬಿಡುವು ಎಂದು ಕೆಳಗೆ {name} ಅವರಿಗೆ ತಿಳಿಸಿ. | |
| `times.wantsToMeet` | {name} wants to meet you | {name} ನಿಮ್ಮನ್ನು ಭೇಟಿಯಾಗಲು ಬಯಸುತ್ತಾರೆ | |
| `times.willMeet` | You will meet {name} | {name} ಅವರನ್ನು ಭೇಟಿಯಾಗುವುದು ನಿಗದಿಯಾಯಿತು | |
| `times.at` | At {place} | ಸ್ಥಳ: {place} | |
| `times.yourHome` | At your home | ಸ್ಥಳ: ನಿಮ್ಮ ಮನೆ | |
| `times.theirHome` | At {name}'s home | ಸ್ಥಳ: {name} ಅವರ ಮನೆ | |
| `times.noPlace` | Place not decided yet | ಸ್ಥಳ ಇನ್ನೂ ನಿಗದಿಯಾಗಿಲ್ಲ | |
| `times.map` | Open in Maps | ನಕ್ಷೆಯಲ್ಲಿ ನೋಡಿ | |
| `guest.loading` | Opening your letter… | ನಿಮ್ಮ ಪತ್ರ ತೆರೆಯುತ್ತಿದೆ… | |
| `guest.offlineTitle` | No connection | ಇಂಟರ್ನೆಟ್ ಇಲ್ಲ | |
| `guest.offlineBody` | Check your internet and try again. | ಇಂಟರ್ನೆಟ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ. | |
| `guest.tryAgain` | Try again | ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ | |
| `guest.closedTitle` | This letter can't be opened | ಈ ಪತ್ರ ತೆರೆಯಲು ಆಗುವುದಿಲ್ಲ | |
| `guest.closedBody` | The link has expired or was cancelled. Ask for a new one. | ಲಿಂಕ್ ಅವಧಿ ಮುಗಿದಿದೆ ಅಥವಾ ರದ್ದಾಗಿದೆ. ಹೊಸ ಲಿಂಕ್ ಕೇಳಿ. | |
| `guest.call` | Call {name} | {name} ಅವರಿಗೆ ಫೋನ್ ಮಾಡಿ | |
| `guest.callNote` | Your phone will open. Press its call button. | ನಿಮ್ಮ ಫೋನ್ ತೆರೆಯುತ್ತದೆ. ಅದರಲ್ಲಿ ಕರೆ ಬಟನ್ ಒತ್ತಿ. | |
| `guest.replyTitle` | Answer {name} | {name} ಅವರಿಗೆ ಉತ್ತರಿಸಿ | |
| `guest.replyByVoice` | Reply by voice | ಮಾತನಾಡಿ ಉತ್ತರಿಸಿ | |
| `guest.writeBack` | Write back | ಬರೆದು ಉತ್ತರಿಸಿ | |
| `guest.writeLabel` | Your answer | ನಿಮ್ಮ ಉತ್ತರ | |
| `guest.send` | Send | ಕಳುಹಿಸಿ | |
| `guest.sending` | Sending… | ಕಳುಹಿಸಲಾಗುತ್ತಿದೆ… | |
| `guest.cancel` | Go back | ಹಿಂದೆ ಹೋಗಿ | |
| `guest.sentTitle` | Sent to {name} | {name} ಅವರಿಗೆ ಕಳುಹಿಸಲಾಗಿದೆ | |
| `guest.sentBody` | You can close this page now. | ಈಗ ಈ ಪುಟವನ್ನು ಮುಚ್ಚಬಹುದು. | |
| `guest.keptTitle` | Saved on this phone | ಈ ಫೋನ್‌ನಲ್ಲಿ ಉಳಿಸಲಾಗಿದೆ | |
| `guest.keptBody` | There's no internet right now. Keep this page open, and it will be sent when you're back online. | ಈಗ ಇಂಟರ್ನೆಟ್ ಇಲ್ಲ. ಈ ಪುಟವನ್ನು ತೆರೆದೇ ಇಡಿ. ಇಂಟರ್ನೆಟ್ ಬಂದಾಗ ಕಳುಹಿಸಲಾಗುತ್ತದೆ. | |
| `guest.replyAgain` | Send another reply | ಇನ್ನೊಂದು ಉತ್ತರ ಕಳುಹಿಸಿ | |
| `guest.failed` | That didn't send. Please try again. | ಕಳುಹಿಸಲು ಆಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ. | |
| `guest.askTitle` **(consent)** | Before you answer | ಉತ್ತರಿಸುವ ಮೊದಲು | |
| `guest.askWho` **(consent)** | Only {name} gets your answer. | ನಿಮ್ಮ ಉತ್ತರ {name} ಅವರಿಗೆ ಮಾತ್ರ ಸಿಗುತ್ತದೆ. | |
| `guest.askSarvam` **(consent)** | Sarvam AI, a company in India, writes down your words and translates them for {name}. | Sarvam AI ಎಂಬ ಭಾರತದ ಕಂಪನಿಯು ನಿಮ್ಮ ಮಾತುಗಳನ್ನು ಬರೆದು, {name} ಅವರಿಗಾಗಿ ಅನುವಾದಿಸುತ್ತದೆ. | |
| `guest.askDelete` **(consent)** | Your answer is kept until you delete it. You can do that here at any time. | ನೀವು ಅಳಿಸುವವರೆಗೆ ನಿಮ್ಮ ಉತ್ತರವನ್ನು ಉಳಿಸಲಾಗುತ್ತದೆ. ಯಾವಾಗ ಬೇಕಾದರೂ ಇಲ್ಲಿಯೇ ಅಳಿಸಬಹುದು. | |
| `guest.agree` **(consent)** | Yes, that's fine | ಸರಿ, ನನ್ನ ಒಪ್ಪಿಗೆ ಇದೆ | |
| `guest.disagree` **(consent)** | No, go back | ಬೇಡ, ಹಿಂದೆ ಹೋಗಿ | |
| `guest.deleteAnswer` | Delete my answer | ನನ್ನ ಉತ್ತರ ಅಳಿಸಿ | |
| `guest.deleteSure` | Delete everything you sent here? | ನೀವು ಇಲ್ಲಿ ಕಳುಹಿಸಿದ ಎಲ್ಲವನ್ನೂ ಅಳಿಸಬೇಕೇ? | |
| `guest.deleteBody` | Nobody will be able to hear or read it any more, and it can't be brought back. | ಇನ್ನು ಯಾರೂ ಅದನ್ನು ಕೇಳಲು ಅಥವಾ ಓದಲು ಆಗುವುದಿಲ್ಲ. ಅದನ್ನು ಮರಳಿ ತರಲು ಆಗುವುದಿಲ್ಲ. | |
| `guest.deleteYes` | Yes, delete it | ಹೌದು, ಅಳಿಸಿ | |
| `guest.deleteNo` | No, keep it | ಬೇಡ, ಇರಲಿ | |
| `guest.deletedTitle` | Your answer is deleted | ನಿಮ್ಮ ಉತ್ತರ ಅಳಿಸಲಾಗಿದೆ | |
| `guest.deletedBody` | Your recordings and words are gone. | ನಿಮ್ಮ ರೆಕಾರ್ಡಿಂಗ್‌ಗಳು ಮತ್ತು ಮಾತುಗಳು ಅಳಿದುಹೋಗಿವೆ. | |
| `guest.deleteFailed` | It isn't deleted yet. Check your internet and try again. | ಇನ್ನೂ ಅಳಿಸಿಲ್ಲ. ಇಂಟರ್ನೆಟ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ. | |
| `guest.neverAsks` | This page never asks for money, a code or a password. | ಈ ಪುಟ ಎಂದಿಗೂ ಹಣ, ಕೋಡ್ ಅಥವಾ ಪಾಸ್‌ವರ್ಡ್ ಕೇಳುವುದಿಲ್ಲ. | |
| `guest.closedDelete` | If you answered this letter, you can still delete your answer. | ಈ ಪತ್ರಕ್ಕೆ ನೀವು ಉತ್ತರಿಸಿದ್ದರೆ, ನಿಮ್ಮ ಉತ್ತರವನ್ನು ಈಗಲೂ ಅಳಿಸಬಹುದು. | |

Dates and times come from the phone, and may differ a little between phones. In India time:

| English | On the page | OK? |
|---|---|---|
| Sunday, 27 December, 8:30 am | ಭಾನುವಾರ, 27 ಡಿಸೆಂಬರ್, ಬೆಳಗ್ಗೆ 8:30 | |
| Monday, 28 December, 12:30 pm | ಸೋಮವಾರ, 28 ಡಿಸೆಂಬರ್, ಮಧ್ಯಾಹ್ನ 12:30 | |
| Friday, 1 January, 7:00 pm | ಶುಕ್ರವಾರ, 1 ಜನವರಿ, ಸಂಜೆ 7:00 | |

## Malayalam (`ml.ts`)

Not checked yet, so people read English.

| Line | English | Draft | OK or better words |
|---|---|---|---|
| `languageNames.en-IN` | English | ഇംഗ്ലീഷ് | |
| `languageNames.hi-IN` | Hindi | ഹിന്ദി | |
| `languageNames.bn-IN` | Bengali | ബംഗാളി | |
| `languageNames.gu-IN` | Gujarati | ഗുജറാത്തി | |
| `languageNames.kn-IN` | Kannada | കന്നഡ | |
| `languageNames.ml-IN` | Malayalam | മലയാളം | |
| `languageNames.mr-IN` | Marathi | മറാഠി | |
| `languageNames.od-IN` | Odia | ഒഡിയ | |
| `languageNames.pa-IN` | Punjabi | പഞ്ചാബി | |
| `languageNames.ta-IN` | Tamil | തമിഴ് | |
| `languageNames.te-IN` | Telugu | തെലുങ്ക് | |
| `letter.from` | From | അയച്ചത് | |
| `letter.to` | To | ലഭിക്കുന്നയാൾ | |
| `player.play` | Play | കേൾക്കൂ | |
| `player.pause` | Pause | നിർത്തൂ | |
| `player.failed` | It didn't play. Tap to try again. | ശബ്ദം വന്നില്ല. വീണ്ടും തൊടൂ. | |
| `thought.listenTo` | Listen to {name} | {name}-ന്റെ ശബ്ദം കേൾക്കൂ | |
| `thought.photoFrom` | A photo from {name} | {name} അയച്ച ഫോട്ടോ | |
| `thought.inLanguage` | In {language} | {language} ഭാഷയിൽ | |
| `thought.findingWords` | Writing down the words… | വാക്കുകൾ എഴുതുന്നു… | |
| `thought.readAloud` | Read it to me | വായിച്ചു കേൾപ്പിക്കൂ | |
| `thought.computerVoice` | A computer voice reads this, not {name}. | ഇത് കമ്പ്യൂട്ടറിന്റെ ശബ്ദമാണ്, {name}-ന്റേതല്ല. | |
| `thought.exactWords` | {name}'s exact words | {name}-ന്റെ സ്വന്തം വാക്കുകൾ | |
| `recorder.start` | Start recording | സംസാരിച്ചു തുടങ്ങൂ | |
| `recorder.stop` | Stop recording | സംസാരം നിർത്തൂ | |
| `recorder.asking` | Allow the microphone to begin | തുടങ്ങാൻ മൈക്ക് ഉപയോഗിക്കാൻ അനുമതി നൽകൂ | |
| `recorder.blocked` | The microphone is off for this page. Turn it on in your browser settings, or write instead. | ഈ പേജിന് മൈക്ക് ഓഫാണ്. ബ്രൗസർ സെറ്റിങ്സിൽ ഓണാക്കൂ, അല്ലെങ്കിൽ എഴുതി അയക്കൂ. | |
| `recorder.unsupported` | This browser can't record. You can write instead. | ഈ ബ്രൗസറിൽ ശബ്ദം റെക്കോർഡ് ചെയ്യാൻ കഴിയില്ല. എഴുതി അയക്കാം. | |
| `recorder.listening` | Listening… | കേൾക്കുന്നു… | |
| `recorder.again` | Record again | വീണ്ടും സംസാരിക്കൂ | |
| `recorder.yours` | Your recording | നിങ്ങളുടെ റെക്കോർഡിങ് | |
| `times.question` | When can you talk to {name} for {minutes} minutes? | {name}-നോട് {minutes} മിനിറ്റ് എപ്പോൾ സംസാരിക്കാം? | |
| `times.none` | None of these | ഇവയൊന്നും വേണ്ട | |
| `times.tapOne` | Tap a time that suits you. | നിങ്ങൾക്ക് സൗകര്യമുള്ള സമയത്തിൽ അമർത്തുക. | |
| `times.listen` | Listen | കേൾക്കുക | |
| `times.stopListening` | Stop | നിർത്തുക | |
| `times.agreed` | You will talk to {name} | {name}-നോട് സംസാരിക്കാനുള്ള സമയം ഉറപ്പിച്ചു | |
| `times.join` | Join the call | കോളിൽ ചേരൂ | |
| `times.keepPhoneNear` | Keep your phone near you then. | ആ സമയത്ത് ഫോൺ അടുത്തു വെക്കൂ. | |
| `times.noneTitle` | None of these times suit you | ഈ സമയങ്ങളൊന്നും നിങ്ങൾക്ക് സൗകര്യമല്ല | |
| `times.over` | These times have passed | ഈ സമയങ്ങൾ കഴിഞ്ഞുപോയി | |
| `times.sayWhen` | Tell {name} below when you are free. | എപ്പോഴാണ് ഒഴിവെന്ന് താഴെ {name}-നോട് പറയൂ. | |
| `times.wantsToMeet` | {name} wants to meet you | {name} നിങ്ങളെ കാണാൻ ആഗ്രഹിക്കുന്നു | |
| `times.willMeet` | You will meet {name} | {name} എന്നയാളെ കാണുന്നത് ഉറപ്പായി | |
| `times.at` | At {place} | സ്ഥലം: {place} | |
| `times.yourHome` | At your home | സ്ഥലം: നിങ്ങളുടെ വീട് | |
| `times.theirHome` | At {name}'s home | സ്ഥലം: {name} എന്നയാളുടെ വീട് | |
| `times.noPlace` | Place not decided yet | സ്ഥലം ഇതുവരെ തീരുമാനിച്ചിട്ടില്ല | |
| `times.map` | Open in Maps | മാപ്പിൽ കാണുക | |
| `guest.loading` | Opening your letter… | നിങ്ങളുടെ കത്ത് തുറക്കുന്നു… | |
| `guest.offlineTitle` | No connection | ഇന്റർനെറ്റ് ഇല്ല | |
| `guest.offlineBody` | Check your internet and try again. | ഇന്റർനെറ്റ് പരിശോധിച്ച് വീണ്ടും ശ്രമിക്കൂ. | |
| `guest.tryAgain` | Try again | വീണ്ടും ശ്രമിക്കൂ | |
| `guest.closedTitle` | This letter can't be opened | ഈ കത്ത് തുറക്കാൻ കഴിയില്ല | |
| `guest.closedBody` | The link has expired or was cancelled. Ask for a new one. | ലിങ്കിന്റെ കാലാവധി കഴിഞ്ഞു, അല്ലെങ്കിൽ റദ്ദാക്കി. പുതിയ ലിങ്ക് ചോദിക്കൂ. | |
| `guest.call` | Call {name} | {name}-നെ വിളിക്കൂ | |
| `guest.callNote` | Your phone will open. Press its call button. | നിങ്ങളുടെ ഫോൺ തുറക്കും. അതിലെ കോൾ ബട്ടൺ അമർത്തൂ. | |
| `guest.replyTitle` | Answer {name} | {name}-ന് മറുപടി നൽകൂ | |
| `guest.replyByVoice` | Reply by voice | സംസാരിച്ച് മറുപടി നൽകൂ | |
| `guest.writeBack` | Write back | എഴുതി മറുപടി നൽകൂ | |
| `guest.writeLabel` | Your answer | നിങ്ങളുടെ മറുപടി | |
| `guest.send` | Send | അയക്കൂ | |
| `guest.sending` | Sending… | അയക്കുന്നു… | |
| `guest.cancel` | Go back | തിരികെ പോകൂ | |
| `guest.sentTitle` | Sent to {name} | {name}-ന് അയച്ചു | |
| `guest.sentBody` | You can close this page now. | ഇനി ഈ പേജ് അടയ്ക്കാം. | |
| `guest.keptTitle` | Saved on this phone | ഈ ഫോണിൽ സൂക്ഷിച്ചു | |
| `guest.keptBody` | There's no internet right now. Keep this page open, and it will be sent when you're back online. | ഇപ്പോൾ ഇന്റർനെറ്റ് ഇല്ല. ഈ പേജ് തുറന്നുതന്നെ വെക്കൂ. ഇന്റർനെറ്റ് വരുമ്പോൾ അയക്കും. | |
| `guest.replyAgain` | Send another reply | മറ്റൊരു മറുപടി അയക്കൂ | |
| `guest.failed` | That didn't send. Please try again. | അയക്കാൻ കഴിഞ്ഞില്ല. വീണ്ടും ശ്രമിക്കൂ. | |
| `guest.askTitle` **(consent)** | Before you answer | മറുപടി നൽകുന്നതിനു മുമ്പ് | |
| `guest.askWho` **(consent)** | Only {name} gets your answer. | നിങ്ങളുടെ മറുപടി {name}-ന് മാത്രമേ ലഭിക്കൂ. | |
| `guest.askSarvam` **(consent)** | Sarvam AI, a company in India, writes down your words and translates them for {name}. | Sarvam AI എന്ന ഇന്ത്യൻ കമ്പനി നിങ്ങളുടെ വാക്കുകൾ എഴുതിയെടുത്ത് {name}-നു വേണ്ടി പരിഭാഷപ്പെടുത്തുന്നു. | |
| `guest.askDelete` **(consent)** | Your answer is kept until you delete it. You can do that here at any time. | നിങ്ങൾ ഇല്ലാതാക്കുന്നതുവരെ നിങ്ങളുടെ മറുപടി സൂക്ഷിക്കും. എപ്പോൾ വേണമെങ്കിലും ഇവിടെ ഇല്ലാതാക്കാം. | |
| `guest.agree` **(consent)** | Yes, that's fine | ശരി, സമ്മതമാണ് | |
| `guest.disagree` **(consent)** | No, go back | വേണ്ട, തിരികെ പോകൂ | |
| `guest.deleteAnswer` | Delete my answer | എന്റെ മറുപടി ഇല്ലാതാക്കൂ | |
| `guest.deleteSure` | Delete everything you sent here? | നിങ്ങൾ ഇവിടെ അയച്ചതെല്ലാം ഇല്ലാതാക്കണോ? | |
| `guest.deleteBody` | Nobody will be able to hear or read it any more, and it can't be brought back. | ഇനി ആർക്കും അത് കേൾക്കാനോ വായിക്കാനോ കഴിയില്ല. അത് തിരികെ കിട്ടില്ല. | |
| `guest.deleteYes` | Yes, delete it | അതെ, ഇല്ലാതാക്കൂ | |
| `guest.deleteNo` | No, keep it | വേണ്ട, ഇരിക്കട്ടെ | |
| `guest.deletedTitle` | Your answer is deleted | നിങ്ങളുടെ മറുപടി ഇല്ലാതാക്കി | |
| `guest.deletedBody` | Your recordings and words are gone. | നിങ്ങളുടെ റെക്കോർഡിങ്ങുകളും വാക്കുകളും നീക്കി. | |
| `guest.deleteFailed` | It isn't deleted yet. Check your internet and try again. | ഇതുവരെ ഇല്ലാതായിട്ടില്ല. ഇന്റർനെറ്റ് പരിശോധിച്ച് വീണ്ടും ശ്രമിക്കൂ. | |
| `guest.neverAsks` | This page never asks for money, a code or a password. | ഈ പേജ് ഒരിക്കലും പണമോ കോഡോ പാസ്‌വേഡോ ചോദിക്കില്ല. | |
| `guest.closedDelete` | If you answered this letter, you can still delete your answer. | ഈ കത്തിന് നിങ്ങൾ മറുപടി അയച്ചിരുന്നെങ്കിൽ, അത് ഇപ്പോഴും ഇല്ലാതാക്കാം. | |

Dates and times come from the phone, and may differ a little between phones. In India time:

| English | On the page | OK? |
|---|---|---|
| Sunday, 27 December, 8:30 am | ഡിസംബർ 27, ഞായറാഴ്‌ച, രാവിലെ 8:30 | |
| Monday, 28 December, 12:30 pm | ഡിസംബർ 28, തിങ്കളാഴ്‌ച, ഉച്ചയ്ക്ക് 12:30 | |
| Friday, 1 January, 7:00 pm | ജനുവരി 1, വെള്ളിയാഴ്‌ച, വൈകുന്നേരം 7:00 | |

## Marathi (`mr.ts`)

Not checked yet, so people read English.

| Line | English | Draft | OK or better words |
|---|---|---|---|
| `languageNames.en-IN` | English | इंग्रजी | |
| `languageNames.hi-IN` | Hindi | हिंदी | |
| `languageNames.bn-IN` | Bengali | बंगाली | |
| `languageNames.gu-IN` | Gujarati | गुजराती | |
| `languageNames.kn-IN` | Kannada | कन्नड | |
| `languageNames.ml-IN` | Malayalam | मल्याळम | |
| `languageNames.mr-IN` | Marathi | मराठी | |
| `languageNames.od-IN` | Odia | ओडिया | |
| `languageNames.pa-IN` | Punjabi | पंजाबी | |
| `languageNames.ta-IN` | Tamil | तमिळ | |
| `languageNames.te-IN` | Telugu | तेलुगू | |
| `letter.from` | From | पाठवणारे | |
| `letter.to` | To | प्रति | |
| `player.play` | Play | ऐका | |
| `player.pause` | Pause | थांबवा | |
| `player.failed` | It didn't play. Tap to try again. | आवाज वाजला नाही. पुन्हा स्पर्श करा. | |
| `thought.listenTo` | Listen to {name} | {name} यांचा आवाज ऐका | |
| `thought.photoFrom` | A photo from {name} | {name} यांनी पाठवलेला फोटो | |
| `thought.inLanguage` | In {language} | {language} भाषेत | |
| `thought.findingWords` | Writing down the words… | शब्द लिहिले जात आहेत… | |
| `thought.readAloud` | Read it to me | वाचून दाखवा | |
| `thought.computerVoice` | A computer voice reads this, not {name}. | हा कॉम्प्युटरचा आवाज आहे, {name} यांचा नाही. | |
| `thought.exactWords` | {name}'s exact words | {name} यांचे स्वतःचे शब्द | |
| `recorder.start` | Start recording | बोलायला सुरुवात करा | |
| `recorder.stop` | Stop recording | बोलणे संपवा | |
| `recorder.asking` | Allow the microphone to begin | सुरू करण्यासाठी माइक वापरण्याची परवानगी द्या | |
| `recorder.blocked` | The microphone is off for this page. Turn it on in your browser settings, or write instead. | या पानासाठी माइक बंद आहे. ब्राउझरच्या सेटिंगमध्ये सुरू करा, किंवा लिहून पाठवा. | |
| `recorder.unsupported` | This browser can't record. You can write instead. | या ब्राउझरमध्ये आवाज रेकॉर्ड होत नाही. तुम्ही लिहून पाठवू शकता. | |
| `recorder.listening` | Listening… | ऐकत आहोत… | |
| `recorder.again` | Record again | पुन्हा बोला | |
| `recorder.yours` | Your recording | तुमचे रेकॉर्डिंग | |
| `times.question` | When can you talk to {name} for {minutes} minutes? | {name} यांच्याशी {minutes} मिनिटे कधी बोलू शकाल? | |
| `times.none` | None of these | यापैकी एकही नाही | |
| `times.tapOne` | Tap a time that suits you. | तुम्हाला सोयीची वेळ दाबा. | |
| `times.listen` | Listen | ऐका | |
| `times.stopListening` | Stop | थांबवा | |
| `times.agreed` | You will talk to {name} | {name} यांच्याशी बोलण्याची वेळ ठरली | |
| `times.join` | Join the call | कॉलमध्ये सामील व्हा | |
| `times.keepPhoneNear` | Keep your phone near you then. | त्या वेळी फोन जवळ ठेवा. | |
| `times.noneTitle` | None of these times suit you | यापैकी कोणतीही वेळ तुम्हाला सोयीची नाही | |
| `times.over` | These times have passed | या वेळा होऊन गेल्या आहेत | |
| `times.sayWhen` | Tell {name} below when you are free. | तुम्ही कधी मोकळे आहात ते खाली {name} यांना सांगा. | |
| `times.wantsToMeet` | {name} wants to meet you | {name} यांना तुम्हाला भेटायचं आहे | |
| `times.willMeet` | You will meet {name} | {name} यांना भेटायचं ठरलं | |
| `times.at` | At {place} | ठिकाण: {place} | |
| `times.yourHome` | At your home | ठिकाण: तुमचं घर | |
| `times.theirHome` | At {name}'s home | ठिकाण: {name} यांचं घर | |
| `times.noPlace` | Place not decided yet | ठिकाण अजून ठरलेलं नाही | |
| `times.map` | Open in Maps | नकाशात पाहा | |
| `guest.loading` | Opening your letter… | तुमचे पत्र उघडत आहे… | |
| `guest.offlineTitle` | No connection | इंटरनेट नाही | |
| `guest.offlineBody` | Check your internet and try again. | इंटरनेट तपासा आणि पुन्हा प्रयत्न करा. | |
| `guest.tryAgain` | Try again | पुन्हा प्रयत्न करा | |
| `guest.closedTitle` | This letter can't be opened | हे पत्र उघडता येत नाही | |
| `guest.closedBody` | The link has expired or was cancelled. Ask for a new one. | लिंकची मुदत संपली आहे किंवा ती रद्द झाली आहे. नवीन लिंक मागा. | |
| `guest.call` | Call {name} | {name} यांना फोन करा | |
| `guest.callNote` | Your phone will open. Press its call button. | तुमचा फोन उघडेल. त्यातील कॉलचे बटण दाबा. | |
| `guest.replyTitle` | Answer {name} | {name} यांना उत्तर द्या | |
| `guest.replyByVoice` | Reply by voice | बोलून उत्तर द्या | |
| `guest.writeBack` | Write back | लिहून उत्तर द्या | |
| `guest.writeLabel` | Your answer | तुमचे उत्तर | |
| `guest.send` | Send | पाठवा | |
| `guest.sending` | Sending… | पाठवत आहोत… | |
| `guest.cancel` | Go back | मागे जा | |
| `guest.sentTitle` | Sent to {name} | {name} यांना पाठवले | |
| `guest.sentBody` | You can close this page now. | आता तुम्ही हे पान बंद करू शकता. | |
| `guest.keptTitle` | Saved on this phone | या फोनवर जपून ठेवले आहे | |
| `guest.keptBody` | There's no internet right now. Keep this page open, and it will be sent when you're back online. | आत्ता इंटरनेट नाही. हे पान उघडेच ठेवा. इंटरनेट आल्यावर पाठवले जाईल. | |
| `guest.replyAgain` | Send another reply | आणखी एक उत्तर पाठवा | |
| `guest.failed` | That didn't send. Please try again. | पाठवता आले नाही. पुन्हा प्रयत्न करा. | |
| `guest.askTitle` **(consent)** | Before you answer | उत्तर देण्यापूर्वी | |
| `guest.askWho` **(consent)** | Only {name} gets your answer. | तुमचे उत्तर फक्त {name} यांनाच मिळेल. | |
| `guest.askSarvam` **(consent)** | Sarvam AI, a company in India, writes down your words and translates them for {name}. | Sarvam AI ही भारतातील कंपनी तुमचे शब्द लिहून घेते आणि {name} यांच्यासाठी त्यांचे भाषांतर करते. | |
| `guest.askDelete` **(consent)** | Your answer is kept until you delete it. You can do that here at any time. | तुम्ही काढून टाकेपर्यंत तुमचे उत्तर जपून ठेवले जाईल. तुम्ही ते कधीही इथून काढून टाकू शकता. | |
| `guest.agree` **(consent)** | Yes, that's fine | हो, चालेल | |
| `guest.disagree` **(consent)** | No, go back | नाही, मागे जा | |
| `guest.deleteAnswer` | Delete my answer | माझे उत्तर काढून टाका | |
| `guest.deleteSure` | Delete everything you sent here? | तुम्ही इथे पाठवलेले सर्व काढून टाकायचे का? | |
| `guest.deleteBody` | Nobody will be able to hear or read it any more, and it can't be brought back. | यापुढे कोणालाही ते ऐकता किंवा वाचता येणार नाही, आणि ते परत आणता येणार नाही. | |
| `guest.deleteYes` | Yes, delete it | हो, काढून टाका | |
| `guest.deleteNo` | No, keep it | नाही, राहू द्या | |
| `guest.deletedTitle` | Your answer is deleted | तुमचे उत्तर काढून टाकले आहे | |
| `guest.deletedBody` | Your recordings and words are gone. | तुमची रेकॉर्डिंग आणि शब्द आता राहिले नाहीत. | |
| `guest.deleteFailed` | It isn't deleted yet. Check your internet and try again. | ते अजून काढले गेले नाही. इंटरनेट तपासा आणि पुन्हा प्रयत्न करा. | |
| `guest.neverAsks` | This page never asks for money, a code or a password. | हे पान कधीही पैसे, कोड किंवा पासवर्ड मागत नाही. | |
| `guest.closedDelete` | If you answered this letter, you can still delete your answer. | तुम्ही या पत्राला उत्तर दिले असेल, तर ते अजूनही काढून टाकू शकता. | |

Dates and times come from the phone, and may differ a little between phones. In India time:

| English | On the page | OK? |
|---|---|---|
| Sunday, 27 December, 8:30 am | रविवार, २७ डिसेंबर, सकाळी ८:३० वा. | |
| Monday, 28 December, 12:30 pm | सोमवार, २८ डिसेंबर, दुपारी १२:३० वा. | |
| Friday, 1 January, 7:00 pm | शुक्रवार, १ जानेवारी, संध्याकाळी ७:०० वा. | |

## Odia (`od.ts`)

Not checked yet, so people read English.

| Line | English | Draft | OK or better words |
|---|---|---|---|
| `languageNames.en-IN` | English | ଇଂରାଜୀ | |
| `languageNames.hi-IN` | Hindi | ହିନ୍ଦୀ | |
| `languageNames.bn-IN` | Bengali | ବଙ୍ଗଳା | |
| `languageNames.gu-IN` | Gujarati | ଗୁଜରାଟୀ | |
| `languageNames.kn-IN` | Kannada | କନ୍ନଡ | |
| `languageNames.ml-IN` | Malayalam | ମାଲାୟାଲମ୍ | |
| `languageNames.mr-IN` | Marathi | ମରାଠୀ | |
| `languageNames.od-IN` | Odia | ଓଡ଼ିଆ | |
| `languageNames.pa-IN` | Punjabi | ପଞ୍ଜାବୀ | |
| `languageNames.ta-IN` | Tamil | ତାମିଲ୍ | |
| `languageNames.te-IN` | Telugu | ତେଲୁଗୁ | |
| `letter.from` | From | ପ୍ରେରକ | |
| `letter.to` | To | ପ୍ରାପକ | |
| `player.play` | Play | ଶୁଣନ୍ତୁ | |
| `player.pause` | Pause | ବନ୍ଦ କରନ୍ତୁ | |
| `player.failed` | It didn't play. Tap to try again. | ସ୍ୱର ବାଜିଲା ନାହିଁ। ପୁଣି ଛୁଅଁନ୍ତୁ। | |
| `thought.listenTo` | Listen to {name} | {name}ଙ୍କ ସ୍ୱର ଶୁଣନ୍ତୁ | |
| `thought.photoFrom` | A photo from {name} | {name} ପଠାଇଥିବା ଫଟୋ | |
| `thought.inLanguage` | In {language} | {language} ଭାଷାରେ | |
| `thought.findingWords` | Writing down the words… | କଥାଗୁଡ଼ିକ ଲେଖାଯାଉଛି… | |
| `thought.readAloud` | Read it to me | ପଢ଼ି ଶୁଣାନ୍ତୁ | |
| `thought.computerVoice` | A computer voice reads this, not {name}. | ଏହା କମ୍ପ୍ୟୁଟରର ସ୍ୱର, {name}ଙ୍କର ନୁହେଁ। | |
| `thought.exactWords` | {name}'s exact words | {name}ଙ୍କ ନିଜ କଥା | |
| `recorder.start` | Start recording | କହିବା ଆରମ୍ଭ କରନ୍ତୁ | |
| `recorder.stop` | Stop recording | କହିବା ଶେଷ କରନ୍ତୁ | |
| `recorder.asking` | Allow the microphone to begin | ଆରମ୍ଭ କରିବାକୁ ମାଇକ୍ ବ୍ୟବହାରର ଅନୁମତି ଦିଅନ୍ତୁ | |
| `recorder.blocked` | The microphone is off for this page. Turn it on in your browser settings, or write instead. | ଏହି ପୃଷ୍ଠା ପାଇଁ ମାଇକ୍ ବନ୍ଦ ଅଛି। ବ୍ରାଉଜର୍ ସେଟିଂସରେ ଚାଲୁ କରନ୍ତୁ, କିମ୍ବା ଲେଖି ପଠାନ୍ତୁ। | |
| `recorder.unsupported` | This browser can't record. You can write instead. | ଏହି ବ୍ରାଉଜର୍‌ରେ ସ୍ୱର ରେକର୍ଡ ହୋଇପାରିବ ନାହିଁ। ଆପଣ ଲେଖି ପଠାଇପାରିବେ। | |
| `recorder.listening` | Listening… | ଶୁଣୁଛୁ… | |
| `recorder.again` | Record again | ପୁଣି କୁହନ୍ତୁ | |
| `recorder.yours` | Your recording | ଆପଣଙ୍କ ରେକର୍ଡିଂ | |
| `times.question` | When can you talk to {name} for {minutes} minutes? | {name}ଙ୍କ ସହ {minutes} ମିନିଟ୍ କେବେ କଥା ହୋଇପାରିବେ? | |
| `times.none` | None of these | ଏଥିରୁ କୌଣସିଟି ନୁହେଁ | |
| `times.tapOne` | Tap a time that suits you. | ଆପଣଙ୍କ ପାଇଁ ସୁବିଧାଜନକ ସମୟ ଉପରେ ଦବାନ୍ତୁ। | |
| `times.listen` | Listen | ଶୁଣନ୍ତୁ | |
| `times.stopListening` | Stop | ବନ୍ଦ କରନ୍ତୁ | |
| `times.agreed` | You will talk to {name} | {name}ଙ୍କ ସହ କଥା ହେବାର ସମୟ ସ୍ଥିର ହେଲା | |
| `times.join` | Join the call | କଲ୍‌ରେ ଯୋଗ ଦିଅନ୍ତୁ | |
| `times.keepPhoneNear` | Keep your phone near you then. | ସେତେବେଳେ ଫୋନ୍ ପାଖରେ ରଖିବେ। | |
| `times.noneTitle` | None of these times suit you | ଏଥିରୁ କୌଣସି ସମୟ ଆପଣଙ୍କୁ ସୁବିଧା ହେଉନାହିଁ | |
| `times.over` | These times have passed | ଏହି ସମୟଗୁଡ଼ିକ ପାର ହୋଇଯାଇଛି | |
| `times.sayWhen` | Tell {name} below when you are free. | ଆପଣ କେବେ ଫାଙ୍କା ଅଛନ୍ତି, ତଳେ {name}ଙ୍କୁ ଜଣାନ୍ତୁ। | |
| `times.wantsToMeet` | {name} wants to meet you | {name} ଆପଣଙ୍କୁ ଭେଟିବାକୁ ଚାହାଁନ୍ତି | |
| `times.willMeet` | You will meet {name} | {name}ଙ୍କ ସହ ଦେଖା ସ୍ଥିର ହୋଇଗଲା | |
| `times.at` | At {place} | ସ୍ଥାନ: {place} | |
| `times.yourHome` | At your home | ସ୍ଥାନ: ଆପଣଙ୍କ ଘର | |
| `times.theirHome` | At {name}'s home | ସ୍ଥାନ: {name}ଙ୍କ ଘର | |
| `times.noPlace` | Place not decided yet | ସ୍ଥାନ ଏପର୍ଯ୍ୟନ୍ତ ସ୍ଥିର ହୋଇନାହିଁ | |
| `times.map` | Open in Maps | ମ୍ୟାପରେ ଦେଖନ୍ତୁ | |
| `guest.loading` | Opening your letter… | ଆପଣଙ୍କ ଚିଠି ଖୋଲୁଛି… | |
| `guest.offlineTitle` | No connection | ଇଣ୍ଟରନେଟ୍ ନାହିଁ | |
| `guest.offlineBody` | Check your internet and try again. | ଇଣ୍ଟରନେଟ୍ ଯାଞ୍ଚ କରି ପୁଣି ଚେଷ୍ଟା କରନ୍ତୁ। | |
| `guest.tryAgain` | Try again | ପୁଣି ଚେଷ୍ଟା କରନ୍ତୁ | |
| `guest.closedTitle` | This letter can't be opened | ଏହି ଚିଠି ଖୋଲାଯାଇପାରୁନାହିଁ | |
| `guest.closedBody` | The link has expired or was cancelled. Ask for a new one. | ଲିଙ୍କର ଅବଧି ସରିଯାଇଛି କିମ୍ବା ଏହା ବାତିଲ୍ ହୋଇଛି। ନୂଆ ଲିଙ୍କ ମାଗନ୍ତୁ। | |
| `guest.call` | Call {name} | {name}ଙ୍କୁ ଫୋନ୍ କରନ୍ତୁ | |
| `guest.callNote` | Your phone will open. Press its call button. | ଆପଣଙ୍କ ଫୋନ୍ ଖୋଲିବ। ସେଥିରେ କଲ୍ ବଟନ୍ ଦବାନ୍ତୁ। | |
| `guest.replyTitle` | Answer {name} | {name}ଙ୍କୁ ଉତ୍ତର ଦିଅନ୍ତୁ | |
| `guest.replyByVoice` | Reply by voice | କହି ଉତ୍ତର ଦିଅନ୍ତୁ | |
| `guest.writeBack` | Write back | ଲେଖି ଉତ୍ତର ଦିଅନ୍ତୁ | |
| `guest.writeLabel` | Your answer | ଆପଣଙ୍କ ଉତ୍ତର | |
| `guest.send` | Send | ପଠାନ୍ତୁ | |
| `guest.sending` | Sending… | ପଠାଯାଉଛି… | |
| `guest.cancel` | Go back | ପଛକୁ ଯାଆନ୍ତୁ | |
| `guest.sentTitle` | Sent to {name} | {name}ଙ୍କୁ ପଠାଗଲା | |
| `guest.sentBody` | You can close this page now. | ଏବେ ଆପଣ ଏହି ପୃଷ୍ଠା ବନ୍ଦ କରିପାରିବେ। | |
| `guest.keptTitle` | Saved on this phone | ଏହି ଫୋନ୍‌ରେ ସାଇତି ରଖାଯାଇଛି | |
| `guest.keptBody` | There's no internet right now. Keep this page open, and it will be sent when you're back online. | ଏବେ ଇଣ୍ଟରନେଟ୍ ନାହିଁ। ଏହି ପୃଷ୍ଠା ଖୋଲା ରଖନ୍ତୁ। ଇଣ୍ଟରନେଟ୍ ଆସିଲେ ପଠାଯିବ। | |
| `guest.replyAgain` | Send another reply | ଆଉ ଏକ ଉତ୍ତର ପଠାନ୍ତୁ | |
| `guest.failed` | That didn't send. Please try again. | ପଠାଯାଇପାରିଲା ନାହିଁ। ପୁଣି ଚେଷ୍ଟା କରନ୍ତୁ। | |
| `guest.askTitle` **(consent)** | Before you answer | ଉତ୍ତର ଦେବା ଆଗରୁ | |
| `guest.askWho` **(consent)** | Only {name} gets your answer. | ଆପଣଙ୍କ ଉତ୍ତର କେବଳ {name}ଙ୍କୁ ମିଳିବ। | |
| `guest.askSarvam` **(consent)** | Sarvam AI, a company in India, writes down your words and translates them for {name}. | Sarvam AI ନାମକ ଭାରତର ଏକ କମ୍ପାନୀ ଆପଣଙ୍କ କଥା ଲେଖେ ଏବଂ {name}ଙ୍କ ପାଇଁ ଅନୁବାଦ କରେ। | |
| `guest.askDelete` **(consent)** | Your answer is kept until you delete it. You can do that here at any time. | ଆପଣ ନ ହଟାଇବା ପର୍ଯ୍ୟନ୍ତ ଆପଣଙ୍କ ଉତ୍ତର ରଖାଯିବ। ଆପଣ ଯେକୌଣସି ସମୟରେ ଏଠାରୁ ହଟାଇପାରିବେ। | |
| `guest.agree` **(consent)** | Yes, that's fine | ହଁ, ଠିକ୍ ଅଛି | |
| `guest.disagree` **(consent)** | No, go back | ନା, ପଛକୁ ଯାଆନ୍ତୁ | |
| `guest.deleteAnswer` | Delete my answer | ମୋ ଉତ୍ତର ହଟାନ୍ତୁ | |
| `guest.deleteSure` | Delete everything you sent here? | ଆପଣ ଏଠାରେ ପଠାଇଥିବା ସବୁକିଛି ହଟାଇବେ କି? | |
| `guest.deleteBody` | Nobody will be able to hear or read it any more, and it can't be brought back. | ଆଉ କେହି ଏହାକୁ ଶୁଣିପାରିବେ ବା ପଢ଼ିପାରିବେ ନାହିଁ, ଏବଂ ଏହାକୁ ଫେରାଇ ଆଣିହେବ ନାହିଁ। | |
| `guest.deleteYes` | Yes, delete it | ହଁ, ହଟାନ୍ତୁ | |
| `guest.deleteNo` | No, keep it | ନା, ଥାଉ | |
| `guest.deletedTitle` | Your answer is deleted | ଆପଣଙ୍କ ଉତ୍ତର ହଟାଇ ଦିଆଯାଇଛି | |
| `guest.deletedBody` | Your recordings and words are gone. | ଆପଣଙ୍କ ରେକର୍ଡିଂ ଓ କଥା ଆଉ ନାହିଁ। | |
| `guest.deleteFailed` | It isn't deleted yet. Check your internet and try again. | ଏହା ଏପର୍ଯ୍ୟନ୍ତ ହଟିନାହିଁ। ଇଣ୍ଟରନେଟ୍ ଯାଞ୍ଚ କରି ପୁଣି ଚେଷ୍ଟା କରନ୍ତୁ। | |
| `guest.neverAsks` | This page never asks for money, a code or a password. | ଏହି ପୃଷ୍ଠା କେବେ ବି ଟଙ୍କା, କୌଣସି କୋଡ୍ କିମ୍ବା ପାସୱାର୍ଡ ମାଗେ ନାହିଁ। | |
| `guest.closedDelete` | If you answered this letter, you can still delete your answer. | ଯଦି ଆପଣ ଏହି ଚିଠିର ଉତ୍ତର ଦେଇଥିଲେ, ତେବେ ଏବେ ବି ତାହା ହଟାଇପାରିବେ। | |

Dates and times come from the phone, and may differ a little between phones. In India time:

| English | On the page | OK? |
|---|---|---|
| Sunday, 27 December, 8:30 am | ରବିବାର, ଡିସେମ୍ବର 27, ସକାଳ 8:30 | |
| Monday, 28 December, 12:30 pm | ସୋମବାର, ଡିସେମ୍ବର 28, ଅପରାହ୍ନ 12:30 | |
| Friday, 1 January, 7:00 pm | ଶୁକ୍ରବାର, ଜାନୁଆରୀ 1, ସନ୍ଧ୍ୟା 7:00 | |

## Punjabi (`pa.ts`)

Not checked yet, so people read English.

| Line | English | Draft | OK or better words |
|---|---|---|---|
| `languageNames.en-IN` | English | ਅੰਗਰੇਜ਼ੀ | |
| `languageNames.hi-IN` | Hindi | ਹਿੰਦੀ | |
| `languageNames.bn-IN` | Bengali | ਬੰਗਾਲੀ | |
| `languageNames.gu-IN` | Gujarati | ਗੁਜਰਾਤੀ | |
| `languageNames.kn-IN` | Kannada | ਕੰਨੜ | |
| `languageNames.ml-IN` | Malayalam | ਮਲਿਆਲਮ | |
| `languageNames.mr-IN` | Marathi | ਮਰਾਠੀ | |
| `languageNames.od-IN` | Odia | ਉੜੀਆ | |
| `languageNames.pa-IN` | Punjabi | ਪੰਜਾਬੀ | |
| `languageNames.ta-IN` | Tamil | ਤਮਿਲ | |
| `languageNames.te-IN` | Telugu | ਤੇਲਗੂ | |
| `letter.from` | From | ਭੇਜਣ ਵਾਲੇ | |
| `letter.to` | To | ਸੇਵਾ ਵਿੱਚ | |
| `player.play` | Play | ਸੁਣੋ | |
| `player.pause` | Pause | ਰੋਕੋ | |
| `player.failed` | It didn't play. Tap to try again. | ਆਵਾਜ਼ ਨਹੀਂ ਚੱਲੀ। ਦੁਬਾਰਾ ਛੂਹੋ। | |
| `thought.listenTo` | Listen to {name} | {name} ਦੀ ਆਵਾਜ਼ ਸੁਣੋ | |
| `thought.photoFrom` | A photo from {name} | {name} ਦੀ ਭੇਜੀ ਫ਼ੋਟੋ | |
| `thought.inLanguage` | In {language} | {language} ਵਿੱਚ | |
| `thought.findingWords` | Writing down the words… | ਸ਼ਬਦ ਲਿਖੇ ਜਾ ਰਹੇ ਹਨ… | |
| `thought.readAloud` | Read it to me | ਪੜ੍ਹ ਕੇ ਸੁਣਾਓ | |
| `thought.computerVoice` | A computer voice reads this, not {name}. | ਇਹ ਕੰਪਿਊਟਰ ਦੀ ਆਵਾਜ਼ ਹੈ, {name} ਦੀ ਨਹੀਂ। | |
| `thought.exactWords` | {name}'s exact words | {name} ਦੇ ਆਪਣੇ ਸ਼ਬਦ | |
| `recorder.start` | Start recording | ਬੋਲਣਾ ਸ਼ੁਰੂ ਕਰੋ | |
| `recorder.stop` | Stop recording | ਬੋਲਣਾ ਖ਼ਤਮ ਕਰੋ | |
| `recorder.asking` | Allow the microphone to begin | ਸ਼ੁਰੂ ਕਰਨ ਲਈ ਮਾਈਕ ਵਰਤਣ ਦੀ ਇਜਾਜ਼ਤ ਦਿਓ | |
| `recorder.blocked` | The microphone is off for this page. Turn it on in your browser settings, or write instead. | ਇਸ ਪੰਨੇ ਲਈ ਮਾਈਕ ਬੰਦ ਹੈ। ਬ੍ਰਾਊਜ਼ਰ ਦੀ ਸੈਟਿੰਗ ਵਿੱਚ ਚਾਲੂ ਕਰੋ, ਜਾਂ ਲਿਖ ਕੇ ਭੇਜੋ। | |
| `recorder.unsupported` | This browser can't record. You can write instead. | ਇਸ ਬ੍ਰਾਊਜ਼ਰ ਵਿੱਚ ਆਵਾਜ਼ ਰਿਕਾਰਡ ਨਹੀਂ ਹੋ ਸਕਦੀ। ਤੁਸੀਂ ਲਿਖ ਕੇ ਭੇਜ ਸਕਦੇ ਹੋ। | |
| `recorder.listening` | Listening… | ਸੁਣ ਰਹੇ ਹਾਂ… | |
| `recorder.again` | Record again | ਦੁਬਾਰਾ ਬੋਲੋ | |
| `recorder.yours` | Your recording | ਤੁਹਾਡੀ ਰਿਕਾਰਡਿੰਗ | |
| `times.question` | When can you talk to {name} for {minutes} minutes? | {name} ਨਾਲ {minutes} ਮਿੰਟ ਗੱਲ ਕਦੋਂ ਕਰ ਸਕਦੇ ਹੋ? | |
| `times.none` | None of these | ਇਨ੍ਹਾਂ ਵਿੱਚੋਂ ਕੋਈ ਨਹੀਂ | |
| `times.tapOne` | Tap a time that suits you. | ਜੋ ਸਮਾਂ ਤੁਹਾਨੂੰ ਠੀਕ ਲੱਗੇ, ਉਸ ਉੱਤੇ ਦਬਾਓ। | |
| `times.listen` | Listen | ਸੁਣੋ | |
| `times.stopListening` | Stop | ਰੋਕੋ | |
| `times.agreed` | You will talk to {name} | {name} ਨਾਲ ਗੱਲ ਕਰਨ ਦਾ ਸਮਾਂ ਪੱਕਾ ਹੋ ਗਿਆ | |
| `times.join` | Join the call | ਕਾਲ ਵਿੱਚ ਸ਼ਾਮਲ ਹੋਵੋ | |
| `times.keepPhoneNear` | Keep your phone near you then. | ਉਸ ਵੇਲੇ ਫ਼ੋਨ ਆਪਣੇ ਕੋਲ ਰੱਖਣਾ। | |
| `times.noneTitle` | None of these times suit you | ਇਨ੍ਹਾਂ ਵਿੱਚੋਂ ਕੋਈ ਸਮਾਂ ਤੁਹਾਨੂੰ ਠੀਕ ਨਹੀਂ | |
| `times.over` | These times have passed | ਇਹ ਸਮੇਂ ਲੰਘ ਚੁੱਕੇ ਹਨ | |
| `times.sayWhen` | Tell {name} below when you are free. | ਤੁਸੀਂ ਕਦੋਂ ਵਿਹਲੇ ਹੋ, ਹੇਠਾਂ {name} ਨੂੰ ਦੱਸੋ। | |
| `times.wantsToMeet` | {name} wants to meet you | {name} ਤੁਹਾਨੂੰ ਮਿਲਣਾ ਚਾਹੁੰਦੇ ਹਨ | |
| `times.willMeet` | You will meet {name} | {name} ਨੂੰ ਮਿਲਣਾ ਤੈਅ ਹੋ ਗਿਆ | |
| `times.at` | At {place} | ਥਾਂ: {place} | |
| `times.yourHome` | At your home | ਥਾਂ: ਤੁਹਾਡਾ ਘਰ | |
| `times.theirHome` | At {name}'s home | ਥਾਂ: {name} ਦਾ ਘਰ | |
| `times.noPlace` | Place not decided yet | ਥਾਂ ਹਾਲੇ ਤੈਅ ਨਹੀਂ ਹੋਈ | |
| `times.map` | Open in Maps | ਨਕਸ਼ੇ ਵਿੱਚ ਵੇਖੋ | |
| `guest.loading` | Opening your letter… | ਤੁਹਾਡੀ ਚਿੱਠੀ ਖੁੱਲ੍ਹ ਰਹੀ ਹੈ… | |
| `guest.offlineTitle` | No connection | ਇੰਟਰਨੈੱਟ ਨਹੀਂ ਹੈ | |
| `guest.offlineBody` | Check your internet and try again. | ਇੰਟਰਨੈੱਟ ਵੇਖ ਕੇ ਦੁਬਾਰਾ ਕੋਸ਼ਿਸ਼ ਕਰੋ। | |
| `guest.tryAgain` | Try again | ਦੁਬਾਰਾ ਕੋਸ਼ਿਸ਼ ਕਰੋ | |
| `guest.closedTitle` | This letter can't be opened | ਇਹ ਚਿੱਠੀ ਨਹੀਂ ਖੁੱਲ੍ਹ ਸਕਦੀ | |
| `guest.closedBody` | The link has expired or was cancelled. Ask for a new one. | ਲਿੰਕ ਦੀ ਮਿਆਦ ਮੁੱਕ ਗਈ ਹੈ ਜਾਂ ਇਹ ਰੱਦ ਹੋ ਗਿਆ ਹੈ। ਨਵਾਂ ਲਿੰਕ ਮੰਗੋ। | |
| `guest.call` | Call {name} | {name} ਨੂੰ ਫ਼ੋਨ ਕਰੋ | |
| `guest.callNote` | Your phone will open. Press its call button. | ਤੁਹਾਡਾ ਫ਼ੋਨ ਖੁੱਲ੍ਹੇਗਾ। ਉਸ ਵਿੱਚ ਕਾਲ ਵਾਲਾ ਬਟਨ ਦਬਾਓ। | |
| `guest.replyTitle` | Answer {name} | {name} ਨੂੰ ਜਵਾਬ ਦਿਓ | |
| `guest.replyByVoice` | Reply by voice | ਬੋਲ ਕੇ ਜਵਾਬ ਦਿਓ | |
| `guest.writeBack` | Write back | ਲਿਖ ਕੇ ਜਵਾਬ ਦਿਓ | |
| `guest.writeLabel` | Your answer | ਤੁਹਾਡਾ ਜਵਾਬ | |
| `guest.send` | Send | ਭੇਜੋ | |
| `guest.sending` | Sending… | ਭੇਜਿਆ ਜਾ ਰਿਹਾ ਹੈ… | |
| `guest.cancel` | Go back | ਵਾਪਸ ਜਾਓ | |
| `guest.sentTitle` | Sent to {name} | {name} ਨੂੰ ਭੇਜ ਦਿੱਤਾ | |
| `guest.sentBody` | You can close this page now. | ਹੁਣ ਤੁਸੀਂ ਇਹ ਪੰਨਾ ਬੰਦ ਕਰ ਸਕਦੇ ਹੋ। | |
| `guest.keptTitle` | Saved on this phone | ਇਸ ਫ਼ੋਨ ਵਿੱਚ ਸਾਂਭ ਲਿਆ ਹੈ | |
| `guest.keptBody` | There's no internet right now. Keep this page open, and it will be sent when you're back online. | ਹੁਣੇ ਇੰਟਰਨੈੱਟ ਨਹੀਂ ਹੈ। ਇਹ ਪੰਨਾ ਖੁੱਲ੍ਹਾ ਰੱਖੋ। ਇੰਟਰਨੈੱਟ ਆਉਣ 'ਤੇ ਭੇਜ ਦਿੱਤਾ ਜਾਵੇਗਾ। | |
| `guest.replyAgain` | Send another reply | ਇੱਕ ਹੋਰ ਜਵਾਬ ਭੇਜੋ | |
| `guest.failed` | That didn't send. Please try again. | ਭੇਜਿਆ ਨਹੀਂ ਗਿਆ। ਦੁਬਾਰਾ ਕੋਸ਼ਿਸ਼ ਕਰੋ। | |
| `guest.askTitle` **(consent)** | Before you answer | ਜਵਾਬ ਦੇਣ ਤੋਂ ਪਹਿਲਾਂ | |
| `guest.askWho` **(consent)** | Only {name} gets your answer. | ਤੁਹਾਡਾ ਜਵਾਬ ਸਿਰਫ਼ {name} ਨੂੰ ਮਿਲੇਗਾ। | |
| `guest.askSarvam` **(consent)** | Sarvam AI, a company in India, writes down your words and translates them for {name}. | Sarvam AI, ਭਾਰਤ ਦੀ ਇੱਕ ਕੰਪਨੀ, ਤੁਹਾਡੇ ਸ਼ਬਦ ਲਿਖਦੀ ਹੈ ਅਤੇ {name} ਲਈ ਉਨ੍ਹਾਂ ਦਾ ਅਨੁਵਾਦ ਕਰਦੀ ਹੈ। | |
| `guest.askDelete` **(consent)** | Your answer is kept until you delete it. You can do that here at any time. | ਜਦੋਂ ਤੱਕ ਤੁਸੀਂ ਨਹੀਂ ਮਿਟਾਉਂਦੇ, ਤੁਹਾਡਾ ਜਵਾਬ ਸਾਂਭਿਆ ਰਹੇਗਾ। ਤੁਸੀਂ ਇਸ ਨੂੰ ਕਦੇ ਵੀ ਇੱਥੋਂ ਮਿਟਾ ਸਕਦੇ ਹੋ। | |
| `guest.agree` **(consent)** | Yes, that's fine | ਹਾਂ, ਠੀਕ ਹੈ | |
| `guest.disagree` **(consent)** | No, go back | ਨਹੀਂ, ਵਾਪਸ ਜਾਓ | |
| `guest.deleteAnswer` | Delete my answer | ਮੇਰਾ ਜਵਾਬ ਮਿਟਾਓ | |
| `guest.deleteSure` | Delete everything you sent here? | ਇੱਥੇ ਤੁਹਾਡਾ ਭੇਜਿਆ ਸਭ ਕੁਝ ਮਿਟਾਉਣਾ ਹੈ? | |
| `guest.deleteBody` | Nobody will be able to hear or read it any more, and it can't be brought back. | ਫਿਰ ਕੋਈ ਵੀ ਇਸ ਨੂੰ ਸੁਣ ਜਾਂ ਪੜ੍ਹ ਨਹੀਂ ਸਕੇਗਾ, ਅਤੇ ਇਹ ਵਾਪਸ ਨਹੀਂ ਲਿਆਂਦਾ ਜਾ ਸਕਦਾ। | |
| `guest.deleteYes` | Yes, delete it | ਹਾਂ, ਮਿਟਾਓ | |
| `guest.deleteNo` | No, keep it | ਨਹੀਂ, ਰਹਿਣ ਦਿਓ | |
| `guest.deletedTitle` | Your answer is deleted | ਤੁਹਾਡਾ ਜਵਾਬ ਮਿਟਾ ਦਿੱਤਾ ਗਿਆ ਹੈ | |
| `guest.deletedBody` | Your recordings and words are gone. | ਤੁਹਾਡੀਆਂ ਰਿਕਾਰਡਿੰਗਾਂ ਅਤੇ ਸ਼ਬਦ ਹੁਣ ਨਹੀਂ ਹਨ। | |
| `guest.deleteFailed` | It isn't deleted yet. Check your internet and try again. | ਇਹ ਹਾਲੇ ਨਹੀਂ ਮਿਟਿਆ। ਇੰਟਰਨੈੱਟ ਵੇਖ ਕੇ ਦੁਬਾਰਾ ਕੋਸ਼ਿਸ਼ ਕਰੋ। | |
| `guest.neverAsks` | This page never asks for money, a code or a password. | ਇਹ ਪੰਨਾ ਕਦੇ ਵੀ ਪੈਸੇ, ਕੋਈ ਕੋਡ ਜਾਂ ਪਾਸਵਰਡ ਨਹੀਂ ਮੰਗਦਾ। | |
| `guest.closedDelete` | If you answered this letter, you can still delete your answer. | ਜੇ ਤੁਸੀਂ ਇਸ ਚਿੱਠੀ ਦਾ ਜਵਾਬ ਦਿੱਤਾ ਸੀ, ਤਾਂ ਤੁਸੀਂ ਉਹ ਹਾਲੇ ਵੀ ਮਿਟਾ ਸਕਦੇ ਹੋ। | |

Dates and times come from the phone, and may differ a little between phones. In India time:

| English | On the page | OK? |
|---|---|---|
| Sunday, 27 December, 8:30 am | ਐਤਵਾਰ, 27 ਦਸੰਬਰ, ਸਵੇਰੇ 8:30 ਵਜੇ | |
| Monday, 28 December, 12:30 pm | ਸੋਮਵਾਰ, 28 ਦਸੰਬਰ, ਦੁਪਹਿਰੇ 12:30 ਵਜੇ | |
| Friday, 1 January, 7:00 pm | ਸ਼ੁੱਕਰਵਾਰ, 1 ਜਨਵਰੀ, ਸ਼ਾਮੀਂ 7:00 ਵਜੇ | |

## Tamil (`ta.ts`)

Not checked yet, so people read English.

| Line | English | Draft | OK or better words |
|---|---|---|---|
| `languageNames.en-IN` | English | ஆங்கிலம் | |
| `languageNames.hi-IN` | Hindi | இந்தி | |
| `languageNames.bn-IN` | Bengali | வங்காளம் | |
| `languageNames.gu-IN` | Gujarati | குஜராத்தி | |
| `languageNames.kn-IN` | Kannada | கன்னடம் | |
| `languageNames.ml-IN` | Malayalam | மலையாளம் | |
| `languageNames.mr-IN` | Marathi | மராத்தி | |
| `languageNames.od-IN` | Odia | ஒடியா | |
| `languageNames.pa-IN` | Punjabi | பஞ்சாபி | |
| `languageNames.ta-IN` | Tamil | தமிழ் | |
| `languageNames.te-IN` | Telugu | தெலுங்கு | |
| `letter.from` | From | அனுப்பியவர் | |
| `letter.to` | To | பெறுபவர் | |
| `player.play` | Play | கேட்க | |
| `player.pause` | Pause | நிறுத்த | |
| `player.failed` | It didn't play. Tap to try again. | ஒலி வரவில்லை. மீண்டும் தொடுங்கள். | |
| `thought.listenTo` | Listen to {name} | {name} குரலைக் கேளுங்கள் | |
| `thought.photoFrom` | A photo from {name} | {name} அனுப்பிய படம் | |
| `thought.inLanguage` | In {language} | {language} மொழியில் | |
| `thought.findingWords` | Writing down the words… | சொற்கள் எழுதப்படுகின்றன… | |
| `thought.readAloud` | Read it to me | படித்துக் காட்டுங்கள் | |
| `thought.computerVoice` | A computer voice reads this, not {name}. | இது கணினியின் குரல், {name} குரல் அல்ல. | |
| `thought.exactWords` | {name}'s exact words | {name} சொன்ன சொற்கள், அப்படியே | |
| `recorder.start` | Start recording | பேசத் தொடங்குங்கள் | |
| `recorder.stop` | Stop recording | பேசி முடித்தேன் | |
| `recorder.asking` | Allow the microphone to begin | தொடங்க, மைக்கைப் பயன்படுத்த அனுமதி கொடுங்கள் | |
| `recorder.blocked` | The microphone is off for this page. Turn it on in your browser settings, or write instead. | இந்தப் பக்கத்துக்கு மைக் அணைக்கப்பட்டுள்ளது. உலாவியின் அமைப்புகளில் இயக்குங்கள், அல்லது எழுதி அனுப்புங்கள். | |
| `recorder.unsupported` | This browser can't record. You can write instead. | இந்த உலாவியில் குரல் பதிவு செய்ய முடியாது. எழுதி அனுப்பலாம். | |
| `recorder.listening` | Listening… | கேட்டுக்கொண்டிருக்கிறோம்… | |
| `recorder.again` | Record again | மீண்டும் பேசுங்கள் | |
| `recorder.yours` | Your recording | உங்கள் குரல் பதிவு | |
| `times.question` | When can you talk to {name} for {minutes} minutes? | {name} உடன் {minutes} நிமிடம் எப்போது பேசலாம்? | |
| `times.none` | None of these | இவற்றில் எதுவும் இல்லை | |
| `times.tapOne` | Tap a time that suits you. | உங்களுக்கு ஏற்ற நேரத்தைத் தொடுங்கள். | |
| `times.listen` | Listen | கேளுங்கள் | |
| `times.stopListening` | Stop | நிறுத்து | |
| `times.agreed` | You will talk to {name} | {name} உடன் பேச நேரம் முடிவானது | |
| `times.join` | Join the call | அழைப்பில் சேருங்கள் | |
| `times.keepPhoneNear` | Keep your phone near you then. | அந்த நேரத்தில் தொலைபேசியை அருகில் வைத்திருங்கள். | |
| `times.noneTitle` | None of these times suit you | இந்த நேரங்கள் எதுவும் உங்களுக்கு ஒத்துவரவில்லை | |
| `times.over` | These times have passed | இந்த நேரங்கள் கடந்துவிட்டன | |
| `times.sayWhen` | Tell {name} below when you are free. | உங்களுக்கு எப்போது நேரம் என்று {name} அறிய, கீழே சொல்லுங்கள். | |
| `times.wantsToMeet` | {name} wants to meet you | {name} உங்களைச் சந்திக்க விரும்புகிறார் | |
| `times.willMeet` | You will meet {name} | {name} உடன் சந்திப்பு முடிவானது | |
| `times.at` | At {place} | இடம்: {place} | |
| `times.yourHome` | At your home | இடம்: உங்கள் வீடு | |
| `times.theirHome` | At {name}'s home | இடம்: {name} வீடு | |
| `times.noPlace` | Place not decided yet | இடம் இன்னும் முடிவாகவில்லை | |
| `times.map` | Open in Maps | வரைபடத்தில் பாருங்கள் | |
| `guest.loading` | Opening your letter… | உங்கள் கடிதம் திறக்கிறது… | |
| `guest.offlineTitle` | No connection | இணைய இணைப்பு இல்லை | |
| `guest.offlineBody` | Check your internet and try again. | இணையத்தைச் சரிபார்த்து மீண்டும் முயலுங்கள். | |
| `guest.tryAgain` | Try again | மீண்டும் முயலுங்கள் | |
| `guest.closedTitle` | This letter can't be opened | இந்தக் கடிதத்தைத் திறக்க முடியவில்லை | |
| `guest.closedBody` | The link has expired or was cancelled. Ask for a new one. | இணைப்பு காலாவதியானது அல்லது ரத்து செய்யப்பட்டது. புதிய இணைப்பைக் கேளுங்கள். | |
| `guest.call` | Call {name} | {name} எண்ணை அழையுங்கள் | |
| `guest.callNote` | Your phone will open. Press its call button. | உங்கள் தொலைபேசி திறக்கும். அதில் அழைப்புப் பொத்தானை அழுத்துங்கள். | |
| `guest.replyTitle` | Answer {name} | {name}-க்குப் பதில் சொல்லுங்கள் | |
| `guest.replyByVoice` | Reply by voice | பேசிப் பதில் சொல்லுங்கள் | |
| `guest.writeBack` | Write back | எழுதிப் பதில் அனுப்புங்கள் | |
| `guest.writeLabel` | Your answer | உங்கள் பதில் | |
| `guest.send` | Send | அனுப்புங்கள் | |
| `guest.sending` | Sending… | அனுப்பப்படுகிறது… | |
| `guest.cancel` | Go back | திரும்பிச் செல்லுங்கள் | |
| `guest.sentTitle` | Sent to {name} | {name}-க்கு அனுப்பப்பட்டது | |
| `guest.sentBody` | You can close this page now. | இனி இந்தப் பக்கத்தை மூடலாம். | |
| `guest.keptTitle` | Saved on this phone | இந்தத் தொலைபேசியில் சேமிக்கப்பட்டது | |
| `guest.keptBody` | There's no internet right now. Keep this page open, and it will be sent when you're back online. | இப்போது இணையம் இல்லை. இந்தப் பக்கத்தைத் திறந்தே வையுங்கள். இணையம் வந்ததும் அனுப்பப்படும். | |
| `guest.replyAgain` | Send another reply | இன்னொரு பதில் அனுப்புங்கள் | |
| `guest.failed` | That didn't send. Please try again. | அனுப்ப முடியவில்லை. மீண்டும் முயலுங்கள். | |
| `guest.askTitle` **(consent)** | Before you answer | பதில் சொல்வதற்கு முன் | |
| `guest.askWho` **(consent)** | Only {name} gets your answer. | உங்கள் பதில் {name}-க்கு மட்டுமே போகும். | |
| `guest.askSarvam` **(consent)** | Sarvam AI, a company in India, writes down your words and translates them for {name}. | Sarvam AI என்ற இந்திய நிறுவனம் உங்கள் சொற்களை எழுதி, {name}-க்காக மொழிபெயர்க்கிறது. | |
| `guest.askDelete` **(consent)** | Your answer is kept until you delete it. You can do that here at any time. | நீங்கள் நீக்கும் வரை உங்கள் பதில் சேமித்து வைக்கப்படும். எப்போது வேண்டுமானாலும் இங்கேயே நீக்கலாம். | |
| `guest.agree` **(consent)** | Yes, that's fine | சரி, சம்மதம் | |
| `guest.disagree` **(consent)** | No, go back | வேண்டாம், திரும்பிச் செல்லுங்கள் | |
| `guest.deleteAnswer` | Delete my answer | என் பதிலை நீக்குங்கள் | |
| `guest.deleteSure` | Delete everything you sent here? | இங்கே நீங்கள் அனுப்பிய அனைத்தையும் நீக்கவா? | |
| `guest.deleteBody` | Nobody will be able to hear or read it any more, and it can't be brought back. | இனி யாராலும் அதைக் கேட்கவோ படிக்கவோ முடியாது. அதைத் திரும்பப் பெற முடியாது. | |
| `guest.deleteYes` | Yes, delete it | ஆம், நீக்குங்கள் | |
| `guest.deleteNo` | No, keep it | வேண்டாம், இருக்கட்டும் | |
| `guest.deletedTitle` | Your answer is deleted | உங்கள் பதில் நீக்கப்பட்டது | |
| `guest.deletedBody` | Your recordings and words are gone. | உங்கள் குரல் பதிவுகளும் சொற்களும் நீக்கப்பட்டுவிட்டன. | |
| `guest.deleteFailed` | It isn't deleted yet. Check your internet and try again. | இன்னும் நீக்கப்படவில்லை. இணையத்தைச் சரிபார்த்து மீண்டும் முயலுங்கள். | |
| `guest.neverAsks` | This page never asks for money, a code or a password. | இந்தப் பக்கம் ஒருபோதும் பணமோ, குறியீடோ, கடவுச்சொல்லோ கேட்காது. | |
| `guest.closedDelete` | If you answered this letter, you can still delete your answer. | இந்தக் கடிதத்துக்கு நீங்கள் பதில் அனுப்பியிருந்தால், அதை இப்போதும் நீக்கலாம். | |

Dates and times come from the phone, and may differ a little between phones. In India time:

| English | On the page | OK? |
|---|---|---|
| Sunday, 27 December, 8:30 am | டிசம்பர் 27, ஞாயிறு, காலை 8:30 மணி | |
| Monday, 28 December, 12:30 pm | டிசம்பர் 28, திங்கள், மதியம் 12:30 மணி | |
| Friday, 1 January, 7:00 pm | ஜனவரி 1, வெள்ளி, மாலை 7:00 மணி | |

## Telugu (`te.ts`)

Not checked yet, so people read English.

| Line | English | Draft | OK or better words |
|---|---|---|---|
| `languageNames.en-IN` | English | ఇంగ్లీష్ | |
| `languageNames.hi-IN` | Hindi | హిందీ | |
| `languageNames.bn-IN` | Bengali | బెంగాలీ | |
| `languageNames.gu-IN` | Gujarati | గుజరాతీ | |
| `languageNames.kn-IN` | Kannada | కన్నడ | |
| `languageNames.ml-IN` | Malayalam | మలయాళ | |
| `languageNames.mr-IN` | Marathi | మరాఠీ | |
| `languageNames.od-IN` | Odia | ఒడియా | |
| `languageNames.pa-IN` | Punjabi | పంజాబీ | |
| `languageNames.ta-IN` | Tamil | తమిళ | |
| `languageNames.te-IN` | Telugu | తెలుగు | |
| `letter.from` | From | పంపినవారు | |
| `letter.to` | To | అందుకునేవారు | |
| `player.play` | Play | వినండి | |
| `player.pause` | Pause | ఆపండి | |
| `player.failed` | It didn't play. Tap to try again. | వినిపించలేదు. మళ్ళీ నొక్కండి. | |
| `thought.listenTo` | Listen to {name} | {name} గొంతు వినండి | |
| `thought.photoFrom` | A photo from {name} | {name} పంపిన ఫోటో | |
| `thought.inLanguage` | In {language} | {language} భాషలో | |
| `thought.findingWords` | Writing down the words… | మాటలు రాస్తున్నాం… | |
| `thought.readAloud` | Read it to me | చదివి వినిపించండి | |
| `thought.computerVoice` | A computer voice reads this, not {name}. | ఇది కంప్యూటర్ గొంతు, {name} గొంతు కాదు. | |
| `thought.exactWords` | {name}'s exact words | {name} సొంత మాటలు | |
| `recorder.start` | Start recording | మాట్లాడటం మొదలుపెట్టండి | |
| `recorder.stop` | Stop recording | మాట్లాడటం ముగించండి | |
| `recorder.asking` | Allow the microphone to begin | మొదలుపెట్టడానికి మైక్ వాడేందుకు అనుమతి ఇవ్వండి | |
| `recorder.blocked` | The microphone is off for this page. Turn it on in your browser settings, or write instead. | ఈ పేజీకి మైక్ ఆఫ్‌లో ఉంది. బ్రౌజర్ సెట్టింగ్స్‌లో ఆన్ చేయండి, లేదా రాసి పంపండి. | |
| `recorder.unsupported` | This browser can't record. You can write instead. | ఈ బ్రౌజర్‌లో గొంతు రికార్డ్ చేయలేము. రాసి పంపవచ్చు. | |
| `recorder.listening` | Listening… | వింటున్నాం… | |
| `recorder.again` | Record again | మళ్ళీ మాట్లాడండి | |
| `recorder.yours` | Your recording | మీ రికార్డింగ్ | |
| `times.question` | When can you talk to {name} for {minutes} minutes? | {name}తో {minutes} నిమిషాలు ఎప్పుడు మాట్లాడగలరు? | |
| `times.none` | None of these | వీటిలో ఏదీ కాదు | |
| `times.tapOne` | Tap a time that suits you. | మీకు వీలైన సమయాన్ని నొక్కండి. | |
| `times.listen` | Listen | వినండి | |
| `times.stopListening` | Stop | ఆపండి | |
| `times.agreed` | You will talk to {name} | {name}తో మాట్లాడే సమయం ఖరారైంది | |
| `times.join` | Join the call | కాల్‌లో చేరండి | |
| `times.keepPhoneNear` | Keep your phone near you then. | ఆ సమయంలో ఫోన్ దగ్గర పెట్టుకోండి. | |
| `times.noneTitle` | None of these times suit you | ఈ సమయాలు ఏవీ మీకు కుదరవు | |
| `times.over` | These times have passed | ఈ సమయాలు దాటిపోయాయి | |
| `times.sayWhen` | Tell {name} below when you are free. | మీకు ఎప్పుడు వీలవుతుందో కింద {name}కి చెప్పండి. | |
| `times.wantsToMeet` | {name} wants to meet you | {name} మిమ్మల్ని కలవాలనుకుంటున్నారు | |
| `times.willMeet` | You will meet {name} | {name}‌ను కలవడం ఖరారైంది | |
| `times.at` | At {place} | స్థలం: {place} | |
| `times.yourHome` | At your home | స్థలం: మీ ఇల్లు | |
| `times.theirHome` | At {name}'s home | స్థలం: {name} ఇల్లు | |
| `times.noPlace` | Place not decided yet | స్థలం ఇంకా నిర్ణయించలేదు | |
| `times.map` | Open in Maps | మ్యాప్‌లో చూడండి | |
| `guest.loading` | Opening your letter… | మీ ఉత్తరం తెరుచుకుంటోంది… | |
| `guest.offlineTitle` | No connection | ఇంటర్నెట్ లేదు | |
| `guest.offlineBody` | Check your internet and try again. | ఇంటర్నెట్ చూసుకుని మళ్ళీ ప్రయత్నించండి. | |
| `guest.tryAgain` | Try again | మళ్ళీ ప్రయత్నించండి | |
| `guest.closedTitle` | This letter can't be opened | ఈ ఉత్తరం తెరవలేము | |
| `guest.closedBody` | The link has expired or was cancelled. Ask for a new one. | లింక్ గడువు ముగిసింది లేదా రద్దు చేశారు. కొత్త లింక్ అడగండి. | |
| `guest.call` | Call {name} | {name}కి ఫోన్ చేయండి | |
| `guest.callNote` | Your phone will open. Press its call button. | మీ ఫోన్ తెరుచుకుంటుంది. అందులో కాల్ బటన్ నొక్కండి. | |
| `guest.replyTitle` | Answer {name} | {name}కి జవాబు ఇవ్వండి | |
| `guest.replyByVoice` | Reply by voice | మాట్లాడి జవాబు ఇవ్వండి | |
| `guest.writeBack` | Write back | రాసి జవాబు ఇవ్వండి | |
| `guest.writeLabel` | Your answer | మీ జవాబు | |
| `guest.send` | Send | పంపండి | |
| `guest.sending` | Sending… | పంపుతున్నాం… | |
| `guest.cancel` | Go back | వెనక్కి వెళ్ళండి | |
| `guest.sentTitle` | Sent to {name} | {name}కి పంపబడింది | |
| `guest.sentBody` | You can close this page now. | ఇక ఈ పేజీ మూసేయవచ్చు. | |
| `guest.keptTitle` | Saved on this phone | ఈ ఫోన్‌లో భద్రంగా ఉంది | |
| `guest.keptBody` | There's no internet right now. Keep this page open, and it will be sent when you're back online. | ఇప్పుడు ఇంటర్నెట్ లేదు. ఈ పేజీ తెరిచే ఉంచండి. ఇంటర్నెట్ రాగానే పంపబడుతుంది. | |
| `guest.replyAgain` | Send another reply | ఇంకో జవాబు పంపండి | |
| `guest.failed` | That didn't send. Please try again. | పంపలేకపోయాం. మళ్ళీ ప్రయత్నించండి. | |
| `guest.askTitle` **(consent)** | Before you answer | జవాబు ఇచ్చే ముందు | |
| `guest.askWho` **(consent)** | Only {name} gets your answer. | మీ జవాబు {name}కి మాత్రమే చేరుతుంది. | |
| `guest.askSarvam` **(consent)** | Sarvam AI, a company in India, writes down your words and translates them for {name}. | Sarvam AI అనే భారతీయ కంపెనీ మీ మాటలను రాసి, {name} కోసం అనువదిస్తుంది. | |
| `guest.askDelete` **(consent)** | Your answer is kept until you delete it. You can do that here at any time. | మీరు తొలగించే వరకు మీ జవాబు భద్రంగా ఉంటుంది. ఎప్పుడైనా ఇక్కడే తొలగించవచ్చు. | |
| `guest.agree` **(consent)** | Yes, that's fine | సరే, నాకు అంగీకారమే | |
| `guest.disagree` **(consent)** | No, go back | వద్దు, వెనక్కి వెళ్ళండి | |
| `guest.deleteAnswer` | Delete my answer | నా జవాబు తొలగించండి | |
| `guest.deleteSure` | Delete everything you sent here? | మీరు ఇక్కడ పంపినవన్నీ తొలగించాలా? | |
| `guest.deleteBody` | Nobody will be able to hear or read it any more, and it can't be brought back. | ఇక ఎవరూ దాన్ని వినలేరు, చదవలేరు. దాన్ని తిరిగి తేలేము. | |
| `guest.deleteYes` | Yes, delete it | అవును, తొలగించండి | |
| `guest.deleteNo` | No, keep it | వద్దు, ఉంచండి | |
| `guest.deletedTitle` | Your answer is deleted | మీ జవాబు తొలగించబడింది | |
| `guest.deletedBody` | Your recordings and words are gone. | మీ రికార్డింగ్‌లు, మాటలు తొలగిపోయాయి. | |
| `guest.deleteFailed` | It isn't deleted yet. Check your internet and try again. | ఇంకా తొలగలేదు. ఇంటర్నెట్ చూసుకుని మళ్ళీ ప్రయత్నించండి. | |
| `guest.neverAsks` | This page never asks for money, a code or a password. | ఈ పేజీ ఎప్పుడూ డబ్బు, కోడ్ లేదా పాస్‌వర్డ్ అడగదు. | |
| `guest.closedDelete` | If you answered this letter, you can still delete your answer. | ఈ ఉత్తరానికి మీరు జవాబు పంపి ఉంటే, దాన్ని ఇప్పటికీ తొలగించవచ్చు. | |

Dates and times come from the phone, and may differ a little between phones. In India time:

| English | On the page | OK? |
|---|---|---|
| Sunday, 27 December, 8:30 am | 27 డిసెంబర్, ఆదివారం, ఉదయం 8:30 | |
| Monday, 28 December, 12:30 pm | 28 డిసెంబర్, సోమవారం, మధ్యాహ్నం 12:30 | |
| Friday, 1 January, 7:00 pm | 1 జనవరి, శుక్రవారం, సాయంత్రం 7:00 | |
