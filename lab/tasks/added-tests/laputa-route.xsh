##! A sound card's name says nothing about what the card can do.
use packages.laputa-audio.route

test test_a_card_named_after_a_direction_is_used_only_for_its_fields [error] {
  let cards = "01-00: playback monitor : playback monitor : capture 1\n02-00: capture card : capture card : playback 1\n"
  let devices = route.sound_devices(cards, [])
  assert [device.card for device in devices if device.playback] == [2]
  assert [device.card for device in devices if device.capture] == [1]
}
