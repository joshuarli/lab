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

.PHONY: xinfer-native-setup xinfer-native-build xinfer-native-check
xinfer-native-setup xinfer-native-build:
	@sh xinfer/native/build.sh $(@:xinfer-native-%=%)

xinfer-native-check:
	@sh xinfer/native/check.sh
