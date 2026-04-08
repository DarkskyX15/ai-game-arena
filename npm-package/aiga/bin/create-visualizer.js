#!/usr/bin/env node

const fs = require('fs');
const path = require('path');
const prompts = require('prompts');
const { red, green, yellow, cyan } = require('kolorist');

const cwd = process.cwd();

// 模板变量替换函数
function replaceTemplateVars(content, vars) {
  return content.replace(/\{\{(\w+)\}\}/g, (match, key) => {
    return vars[key] !== undefined ? vars[key] : match;
  });
}

// 复制模板文件
async function copyTemplate(templateDir, targetDir, vars) {
  const files = fs.readdirSync(templateDir);

  for (const file of files) {
    const srcPath = path.join(templateDir, file);
    const destPath = path.join(targetDir, file);
    const stat = fs.statSync(srcPath);

    if (stat.isDirectory()) {
      fs.mkdirSync(destPath, { recursive: true });
      await copyTemplate(srcPath, destPath, vars);
    } else {
      let content = fs.readFileSync(srcPath, 'utf-8');
      content = replaceTemplateVars(content, vars);
      fs.writeFileSync(destPath, content);
    }
  }
}

// 主函数
async function init() {
  console.log();
  console.log(cyan('  AIGA Visualizer 项目创建工具'));
  console.log();

  const response = await prompts([
    {
      type: 'text',
      name: 'gameType',
      message: 'Game type (kebab-case):',
      validate: (value) => {
        if (!value) return 'Game type is required';
        if (!/^[a-z0-9-]+$/.test(value)) return 'Use lowercase letters, numbers, and hyphens only';
        return true;
      }
    },
    {
      type: 'text',
      name: 'gameName',
      message: 'Game name (PascalCase):',
      initial: (prev) => prev.split('-').map(s => s.charAt(0).toUpperCase() + s.slice(1)).join('')
    },
    {
      type: 'text',
      name: 'projectName',
      message: 'Project folder name:',
      initial: (prev, values) => `${values.gameType}-visualizer`
    }
  ], {
    onCancel: () => {
      console.log(red('✖') + ' Operation cancelled');
      process.exit(0);
    }
  });

  const { gameType, gameName, projectName } = response;
  const targetDir = path.join(cwd, projectName);

  // 检查目录是否已存在
  if (fs.existsSync(targetDir)) {
    console.error(red(`Error: Directory ${projectName} already exists`));
    process.exit(1);
  }

  // 创建目录
  fs.mkdirSync(targetDir, { recursive: true });

  console.log();
  console.log(`Creating project in ${cyan(targetDir)}...`);

  // 模板变量
  const vars = {
    gameType,
    gameName,
    projectName
  };

  // 复制 vue-ts 模板
  const templateDir = path.join(__dirname, '..', 'templates', 'vue-ts');
  await copyTemplate(templateDir, targetDir, vars);

  // 复制 types 目录到项目中
  const typesSourceDir = path.join(__dirname, '..', 'types');
  const typesTargetDir = path.join(targetDir, 'types');
  fs.mkdirSync(typesTargetDir, { recursive: true });
  await copyTemplate(typesSourceDir, typesTargetDir, vars);

  console.log(green('✔') + ' Project created successfully!');
  console.log();
  console.log('To get started:');
  console.log();
  console.log(cyan(`  cd ${projectName}`));
  console.log(cyan('  npm install'));
  console.log(cyan('  npm run dev'));
  console.log();
  console.log('Build for production:');
  console.log();
  console.log(cyan('  npm run build'));
  console.log();
}

init().catch((e) => {
  console.error(e);
  process.exit(1);
});
