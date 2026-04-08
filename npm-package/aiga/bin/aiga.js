#!/usr/bin/env node

const { red, cyan } = require('kolorist');

const args = process.argv.slice(2);
const command = args[0];

function showHelp() {
  console.log();
  console.log(cyan('  AIGA CLI'));
  console.log();
  console.log('  Usage: aiga <command> [options]');
  console.log();
  console.log('  Commands:');
  console.log('    create-visualizer    Create a new Visualizer project');
  console.log();
  console.log('  Options:');
  console.log('    -h, --help          Show help');
  console.log('    -v, --version       Show version');
  console.log();
}

function showVersion() {
  const pkg = require('../package.json');
  console.log(pkg.version);
}

async function main() {
  if (args.includes('-h') || args.includes('--help') || !command) {
    showHelp();
    process.exit(0);
  }

  if (args.includes('-v') || args.includes('--version')) {
    showVersion();
    process.exit(0);
  }

  switch (command) {
    case 'create-visualizer':
      // 执行 create-visualizer 命令
      require('./create-visualizer.js');
      break;
    
    default:
      console.error(red(`Unknown command: ${command}`));
      showHelp();
      process.exit(1);
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
