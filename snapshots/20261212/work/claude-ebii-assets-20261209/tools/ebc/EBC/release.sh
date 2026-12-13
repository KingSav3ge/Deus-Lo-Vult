#!/bin/sh

create_example_conf () {
    echo "Creating example classpath config file: 'example_ebtools.conf'"
    cat > "$1/example_ebtools.conf" <<EOT
################################################################################
##
## Example classpath configuration file. Note that this file must be saved in
## ASCII encoding (or at least it should be read correctly when treated as ASCII)
##
## To make EBC use this example configuration, launch the EBC tool with:
## -Dorg.europabarbarorum.ebc.Classloader::eb.classpath.conf=example_ebtools.conf
##
## All entries that end with 'classpath' are considered lists of libraries that
## the EBC program should automatically add to its classpath. This way you can 
## combine the various EB tools as plugins for the EBC tool.
##
## Use name=value syntax where:
##
##      \${base} refers to the directory in which this file is located
##      the colon (:) separates entries
##      the forward slash (/) delimits directories.
##
## Libraries should not contain spaces, colons or forward slashes in their names
##
## You can use a backslash (\\) at the end of a line to let an entry continue on
## the next line. Lines starting with a exclamation mark (!), semi-colon (;) or
## number/hash-sign (#) are treated as comments and ignored by the program.
##
## To work with characters that fall outside the ASCII range you can use Unicode
## escape sequences. These work as follows: \\uXXXX where XXXX is the hexadecimal
## code of the character to use. E.g.: \\u0416 (Cyrillic capital letter ZHE).
##
################################################################################
## Example JUnit & EBC Test classpath entries:
##
## Assuming you have placed prebuilt JUnit JAR files in \${base}/lib/junit_4 
## this example configuration should ensure that JUnit tests may be executed:
##
#
# ebc.test.classpath=\\
#   \${base}/dist/EBC-Test.jar:\${base}/lib/junit_4/junit.jar
#
################################################################################
## Example plugin classpath entry (CUF):
##
## Assuming you have placed a prebuilt CUF JAR file in \${base}/lib as CUF.jar 
## this example classpath entry should ensure that the CUF tool is available
##
#
# cuf.classpath\\
#   \${base}/lib/CUF.jar
#
EOT

    if [ $? != 0 ]
    then
        abort "Unable to create example classpath config file: '$1/example_ebtools.conf'."
    fi
}

create_sample_libs_properties () {
    echo "Removing JAXB namespace to schema config XSLT"
    rm -f "$1/schema-config.xsl" || abort "Unable to remove XSLT stylesheet: $1/schema-config.xsl"
    
    create_example_conf "$1" && post_release "$1"
}

create_sample_libs_properties_and_copy() {
    create_example_conf "$1" && copy_source_libs_properties "$1"
}

src_dir=`dirname $0`
. "$src_dir/../../installers/release-tool.sh" && release_project ant pre_release create_sample_libs_properties pre_release create_sample_libs_properties_and_copy