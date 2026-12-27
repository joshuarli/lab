let child = spawn run /bin/true ?
with held = child { print "not a with capability" }
