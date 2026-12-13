#!/bin/sh
ldir="`dirname $0`"
jprops=""
defines=""
argv=""
script_job=""
java=""
conf=""
log=""
log_level=""
threads=""
props_parsed=""
chrt_opt=""

display_help () {
    echo "`basename $0` <target [<sub-target>]> [opts/args]"
    echo "Valid targets are:"
    echo "-h, --help                     display this help text"
    echo "-b, --build                    run build script"
    echo "-j, --junit <sub-target>       execute a JUnit TestRunner (runs JUnit tests)"
    echo "-m, --main                     run an arbitrary main target (Java classname)"
    echo "-s, --script                   run arbitrary scripts using the ScriptRunner"
    echo ""
    echo "Note some targets require you to select a sub-target; these support the"
    echo "-h, --help sub-target to get target specific help information."
    echo ""
    echo "Options:"
    echo "-D<name>=<value>               set a Java System property <name> to be <value>"
    echo "                               Note that this script disallows properties that"
    echo "                               may conflict with its own duplicate facilities."
    echo "-j=<java>, --java=<java>       specify 'java' executable to use"
    echo "-cp=<conf>, --classpath=<conf> specify classpath configuration file to use"
    echo "-l=<file>, --log=<file>        specify log file to write to"
    echo "-L=<level>, --log-level<level> specify main filtering level to use for logging"
    echo "-J<opt>                        pass JVM option, cannot be used for Java System"
    echo "                               properties"
    echo "-chrt=<s>, --cpu-governor=<s>  run tools using the specified CPU policy and"
    echo "                               priority. Use to throttle CPU usage, Linux only"
    echo "                               Please note that the script restricts what" 
    echo "                               options may be passed to chrt (safety reasons)."
    echo "-t=<count>,--threads=<count>   Set maximum size for the worker thread pool."
    echo "-W=<arg>                       pass following argument to tools, untouched"
    echo "--                             stop filtering for options, pass on following"
    echo "                               arguments untouched"
}

display_junit_help () {
    echo "`basename $0` $1 [target]"
    echo "Valid targets are:"
    echo "-h, --help                     display this help text"
    echo "sd                             SD TestRunner (org.europabarbarorum.sd)"
    echo "evt                            EVT TestRunner (org.europabarbarorum.evt)"
    echo "cas                            CAS TestRunner (org.europabarbarorum.cas)"
}

exit_msg () {
    echo "$1"
    echo ""
    display_help
    exit $2
}

set_argv () {
    if [ -z "$argv" ]
    then
        argv="'$1'"
    else
        argv="$argv '$1'"
    fi
}

set_jprop () {
    if [ -z "$jprops" ]
    then
        jprops="'$1'"
    else
        jprops="$jprops '$1'"
    fi
}
set_java () {
    if [ -z "$java" ]
    then
        if [ -x "$1" ]
        then
            java="$1"
        else
            exit_msg "Not a valid Java executable: '$1'." 3
        fi
    else
        exit_msg "Duplicate Java setting: '$1'. Java already set to: '$java'" 3
    fi
}

is_all_digits () {
  case $1 in *[!0-9]*) false;; esac
}

set_chrt () {
    is_all_digits "`echo $1 | cut -f2 -d\ `"
    if [  $? != 0 ]
    then
        exit_msg "Invalid/disallowed chrt setting: '$1'." 4
    elif [ -z "$chrt_opt" ]
    then
        if [ -x "`which chrt`" ]
        then
            chrt_opt="$1"
        else
            exit_msg "No chrt executable found." 2
        fi
    else
        exit_msg "Duplicate CPU governor setting: '$1'. Current setting: '$chrt_opt'." 3
    fi
}

set_prop () {
    if [ -z "$defines" ]
    then
        defines="'$1'"
    else
        defines="$defines '$1'"
    fi
}

set_threads () {
    is_all_digits "$1"
    if [ $? != 0 ]
    then
        exit_msg "Invalid thread pool size: '$1'." 3
    elif [ -z "$threads" ]
    then
        threads="$1"
        set_prop "-Dorg.europabarbarorum.ebc.tasks.ThreadPool::poolsize=$1"
    else
        exit_msg "Duplicate thread pool setting: '$1'. Current setting: '$threads'." 3
    fi
}

set_conf () {
    if [ -z "$conf" ]
    then
        conf="$1"
        set_prop "-Dorg.europabarbarorum.ebc.Classloader::eb.classpath.conf=$1"
    else
        exit_msg "Duplicate classpath conf setting: '$1'. Configuration set to: '$conf'" 3
    fi
}

set_log () {
    if [ -z "$log" ]
    then
        log="$1"
        set_prop "-Dorg.europabarbarorum.ebc.Log::log.file=$1"
    else
        exit_msg "Duplicate log file setting: '$1'. Log file set to: '$log'" 3
    fi
}

set_log_level () {
    if [ -z "$log_level" ]
    then
        log_level="$1"
        set_prop "-Dorg.europabarbarorum.ebc.Log::log.level=$1"
    else
        exit_msg "Duplicate log level setting: '$1'. Log level set to: '$log_level'" 3
    fi
}

set_main () {
    set_prop "-Dorg.europabarbarorum.ebc.runner.Main::eb.main=$1"
}

set_script_target () {
    set_main "org.europabarbarorum.ebc.script.ScriptRunner"
}

run_ebc_tools () {
    if [ -z "$conf" ]
    then
        set_conf "$ldir/eblibs.conf"
    fi
    if [ -z "$java" ]
    then
        java="`which java`"
        if [ -z "$java" ]
        then
            exit_msg "Java not available (not found on the PATH)" 2
        fi
    fi

    cmd="'$java' $jprops $defines -jar '$ldir/EBC/dist/EBC.jar' $argv" 
    if [ -z "$chrt_opt" ]
    then
        eval "$cmd"
        return $?
    else
        eval "chrt $chrt_opt $cmd"
        return $?
    fi
}

case "$1" in
-h|--help)
    exit_msg "Usage:" 0
;;
-s|--script)
    set_script_target
    shift 1
;;
-b|--build)
    set_script_target
    set_argv "$ldir/../scripts/build.js"
    shift 1
;;
-j|--junit)
    case "$2" in
    -h|--help)
        display_junit_help "$1"
        exit 0
    ;;
    evt)
        set_main "org.europabarbarorum.evt.TestRunner"
    ;;
    sd)
        set_main "org.europabarbarorum.sd.TestRunner"
    ;;
    cas)
        set_main "org.europabarbarorum.cas.TestRunner"
    ;;
    *)
        if [ -z "$2" ]
        then
            echo "Sub target required."
        else
            echo "Bad sub target: '$2'"
        fi
        echo ""
        display_junit_help "$1"
        exit 3
    ;;
    esac
    shift 2
;;
-m|--main)
    if [ -z "$2" ]
    then
        exit_msg "Main class required." 3
    else
        set_main "$2"
        shift 2
    fi
;;
*)
    if [ -z "$1" ]
    then
        exit_msg "Target required." 1
    else
        exit_msg "Bad target: $1" 1
    fi
;;
esac

for arg in "$@"
do
    if [ -z "$props_parsed" ]
    then
        case "$arg" in
        -J-D*|\
        -Dorg.europabarbarorum.ebc.tasks.ThreadPool::poolsize=*|\
        -Dorg.europabarbarorum.ebc.Classloader::eb.classpath.conf=*|\
        -Dorg.europabarbarorum.ebc.runner.Main::eb.main=*|\
        -Dorg.europabarbarorum.ebc.Log::log.level=*|\
        -Dorg.europabarbarorum.ebc.Log::log.file=*)
            exit_msg "Conflicting System property definition: '$arg'" 3
        ;;
        -D*)
            set_prop "$arg"
        ;;
        -J-*)
            set_jprop "`echo \"$arg\"|cut -c3-`"
        ;;
        -j=*)
            set_java "`echo \"$arg\"|cut -c4-`"
        ;;
        --java=*)
            set_java "`echo \"$arg\"|cut -c8-`"
        ;;
        -cp=*)
            set_conf "`echo \"$arg\"|cut -c5-`"
        ;;
        --classpath=*)
            set_conf "`echo \"$arg\"|cut -c13-`"
        ;;
        -L=*)
            set_log_level "`echo \"$arg\"| cut -c4-`"
        ;;
        --log-level=*)
            set_log_level "`echo \"$arg\"| cut -c13-`"
        ;;
        -l=*)
            set_log "`echo \"$arg\"| cut -c4-`"
        ;;
        --log=*)
            set_log "`echo \"$arg\"| cut -c7-`"
        ;;
        --threads=*)
            set_threads "`echo \"$arg\"| cut -c11-`"
        ;;
        -t=*)
            set_threads "`echo \"$arg\"| cut -c4-`"
        ;;
        -W=*)
            set_argv "`echo \"$arg\"|cut -c4-`"
        ;;
        "-chrt=-b "*|"-chrt=--batch "*|"-chrt=-f "*|"-chrt=--fifo "*|"-chrt=-i 0"|"-chrt=--idle 0"|"-chrt=-o "*|"-chrt=--other "*|"-chrt=-r "*|"-chrt=--rr "*)
            set_chrt "`echo \"$arg\"|cut -c7-`"
        ;;
        -chrt=*)
            arg="`echo \"$arg\"|cut -c7-`"
            exit_msg "Invalid/disallowed chrt setting: '$arg'." 4
        ;;
        "--cpu-governor=-b "*|"--cpu-governor=--batch "*|"--cpu-governor=-f "*|"--cpu-governor=--fifo "*|"--cpu-governor=-i 0"|"--cpu-governor=--idle 0"|"--cpu-governor=-o "*|"--cpu-governor=--other "*|"--cpu-governor=-r "*|"--cpu-governor=--rr "*)
            
            set_chrt "`echo \"$arg\"|cut -c16-`"
        ;;
        --cpu-governor=*)
            arg="`echo \"$arg\"|cut -c16-`"
            exit_msg "Invalid/disallowed chrt setting: '$arg'." 4
        ;;
        --)
            props_parsed="true"
        ;;
        *)
            set_argv "$arg"
        ;;
        esac
    else
        set_argv "$arg"
    fi
done

run_ebc_tools
exit $?