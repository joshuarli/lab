.PHONY: serve stop status neutrino-setup neutrino-serve neutrino-status neutrino-smoke neutrino-stop neutrino-purge

serve:
	@bin/serve

stop:
	@bin/stop

status:
	@bin/status

neutrino-setup neutrino-serve neutrino-status neutrino-smoke neutrino-stop neutrino-purge:
	@python3 lab/neutrino.py $(@:neutrino-%=%)
