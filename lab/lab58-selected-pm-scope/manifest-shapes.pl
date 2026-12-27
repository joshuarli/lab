use strict; use warnings; use JSON::PP;
my $root=shift @ARGV;
sub norm { my ($x)=@_; $x =~ s/^\Q$root\E(?=\/|$)/<scratch>/; return $x; }
sub take { my ($r,$n)=@_; die "truncated" if $n<0 || $n>length($$r); return substr($$r,0,$n,""); }
sub le64 { my ($r)=@_; return unpack("Q<",take($r,8)); }
sub path { my ($r)=@_; my $n=index($$r,"\0"); die "unterminated path" if $n<0; my $p=take($r,$n); take($r,1); die "non-ascii path" if $p =~ /[^\x20-\x7e]/; return norm($p); }
my @reports;
for my $f (@ARGV) {
 open my $in,"<:raw",$f or die "open manifest: $!"; local $/; my $b=<$in>; close $in;
 my $size=length($b);
 die "bad magic" unless take(\$b,8) eq "XSHPREP1";
 my $identity=take(\$b,le64(\$b)); my $key=unpack("H*",take(\$b,32));
 die "wrong key" unless $f =~ /\/\Q$key\E\.manifest\.xshprep$/;
 die "bad tag" unless take(\$b,le64(\$b)) eq "manifest";
 my $payload=take(\$b,le64(\$b)); take(\$b,32); die "extra envelope bytes" if length($b);
 my $layout=unpack("H*",take(\$payload,32)); my $projected=ord(take(\$payload,1)); die "bad projection" if $projected>1;
 my %counts=map { $_=>0 } qw(f a c s l -); my @rows; my @files;
 while(length($payload)) { my $tag=take(\$payload,1); die "bad row" unless exists $counts{$tag}; $counts{$tag}++;
  my @row=($tag,path(\$payload)); push @row,path(\$payload) if $tag =~ /^[fac]$/;
  push @files,$row[2] if $tag eq "f"; push @rows,\@row;
 }
 push @reports,{key=>$key,bytes=>$size,layout=>$layout,projected=>$projected,counts=>\%counts,files=>\@files,rows=>\@rows};
}
print JSON::PP->new->canonical->pretty->encode(\@reports);
