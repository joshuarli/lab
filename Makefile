.PHONY: serve stop status neutrino-setup neutrino-serve neutrino-status neutrino-smoke neutrino-stop neutrino-purge

serve:
	@bin/serve

stop:
	@bin/stop

status:
	@bin/status

neutrino-setup neutrino-serve neutrino-status neutrino-smoke neutrino-stop neutrino-purge:
	@python3 lab/neutrino.py $(@:neutrino-%=%)

.PHONY: xinfer-status xinfer-next xinfer-check xinfer-ratchet xinfer-preflight
xinfer-status xinfer-next xinfer-check xinfer-ratchet:
	@python3 -B xinfer/gate.py $(@:xinfer-%=%)

xinfer-preflight:
	@python3 -B xinfer/test_gate.py

.PHONY: xinfer-native-setup xinfer-native-build xinfer-native-check xinfer-native-stage1-cpu xinfer-native-stage1-metal xinfer-native-stage2-cpu xinfer-native-stage2-metal xinfer-native-stage3-cpu xinfer-native-stage3-metal xinfer-native-stage4-cpu xinfer-native-stage4-metal xinfer-native-stage5-cpu xinfer-native-stage5-metal
xinfer-native-setup xinfer-native-build:
	@sh xinfer/native/build.sh $(@:xinfer-native-%=%)

# Offline XINF-6 tokenizer/protocol/template gates need the pinned metadata
# files; prepare them with: python3 xinfer/native/glimmer_metadata_fetch.py .work/tmp/x6/hf
xinfer-native-check:
	@sh xinfer/native/check.sh
	@sh xinfer/native/stage1.sh cpu
	@sh xinfer/native/stage2.sh cpu
	@sh xinfer/native/stage2_sealed.sh cpu LAB-2-XINF-2-SEALED
	@sh xinfer/native/stage3.sh cpu
	@sh xinfer/native/stage4.sh cpu
	@sh xinfer/native/stage5.sh cpu
	@sh xinfer/native/http_transport_test.sh
	@sh xinfer/native/glimmer_template_test.sh
	@sh xinfer/native/glimmer_protocol_test.sh
	@sh xinfer/native/glimmer_tokenizer_test.sh
	@sh xinfer/native/glimmer_bf16_test.sh
	@sh xinfer/native/tensor_sdpa_test.sh
	@sh xinfer/native/memory_guard_test.sh
	@sh xinfer/native/ceiling_test.sh

xinfer-native-stage1-cpu:
	@sh xinfer/native/stage1.sh cpu

xinfer-native-stage1-metal:
	@sh xinfer/native/stage1.sh gpu

xinfer-native-stage2-cpu:
	@sh xinfer/native/stage2.sh cpu
	@sh xinfer/native/stage2_sealed.sh cpu LAB-2-XINF-2-SEALED

xinfer-native-stage2-metal:
	@sh xinfer/native/stage2.sh gpu
	@sh xinfer/native/stage2_sealed.sh gpu

xinfer-native-stage3-cpu:
	@sh xinfer/native/stage3.sh cpu

xinfer-native-stage3-metal:
	@sh xinfer/native/stage3.sh gpu

xinfer-native-stage4-cpu:
	@sh xinfer/native/stage4.sh cpu

xinfer-native-stage4-metal:
	@sh xinfer/native/stage4.sh gpu

xinfer-native-stage5-cpu:
	@sh xinfer/native/stage5.sh cpu

xinfer-native-stage5-metal:
	@sh xinfer/native/stage5.sh gpu
